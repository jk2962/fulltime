"""Load raw results, fixtures, teams and locked forecasts into BigQuery (dataset `raw`).

    python -m pipeline.load_bq results [CODE ...]   # default: every season
    python -m pipeline.load_bq fixtures
    python -m pipeline.load_bq teams
    python -m pipeline.load_bq forecasts

Git stays the audit record for forecasts. raw.forecasts is an append-only
mirror: a lock file already in the table is never rewritten, and the dbt tests
check the table against it. Needs GCP_PROJECT (and optionally BQ_LOCATION)
plus Application Default Credentials.
"""

import os
import subprocess
import sys

import pandas as pd

from pipeline import ingest

DATASET = "raw"
RESULTS_COLS = ingest.REQUIRED_RAW_COLS + [c for _, cols in ingest.ODDS_SOURCES for c in cols]
FORECAST_GLOBS = ["round-*.csv", "retro-round-*.csv"]


def results_frame(raw, code, loaded_at):
    """One season's raw CSV, cut to the columns dbt reads, all as strings.

    Columns a season's file lacks (an odds source it does not have) are NULL.
    Nothing is parsed here: dbt's staging models do that, and its tests fail
    on bad values.
    """
    missing = [c for c in ingest.REQUIRED_RAW_COLS if c not in raw.columns]
    if missing:
        raise ValueError(f"Season {code}: missing column(s) {missing}")
    out = raw.reindex(columns=RESULTS_COLS).astype("string")
    out["season_code"] = code
    out["season_start"] = 2000 + int(code[:2])  # partition key: "2526" -> 2025
    out["_loaded_at"] = loaded_at
    return out


def new_forecast_files(forecasts_dir, loaded_paths):
    """Locked forecast files (repo-relative paths) not yet in raw.forecasts, oldest first."""
    paths = [
        path
        for season_dir in sorted(p for p in forecasts_dir.iterdir() if p.is_dir())
        for pattern in FORECAST_GLOBS
        for path in sorted(season_dir.glob(pattern))
    ]
    return [p for p in paths if str(p.relative_to(ingest.REPO)) not in set(loaded_paths)]


def forecasts_frame(path, lock_commit, loaded_at):
    """The rows of one locked file plus where and when they were locked."""
    df = pd.read_csv(path)
    df["season"] = path.parent.name
    df["source_path"] = str(path.relative_to(ingest.REPO))
    df["forecast_made_at"] = pd.to_datetime(df["generated_at_utc"], utc=True)
    df["kickoff_utc"] = pd.to_datetime(df["kickoff_utc"], utc=True)
    df["lock_commit"] = lock_commit
    df["_loaded_at"] = loaded_at
    # Whole-round files have no lock_reason; typed string so BigQuery gets a STRING column.
    df["lock_reason"] = df.get("lock_reason", pd.Series(pd.NA, index=df.index)).astype("string")
    # Fixed column set: whole-round and partial locks share one table.
    return df[
        [
            "season", "source_path", "match_id", "matchday", "kickoff_utc", "home", "away",
            "p_home", "p_draw", "p_away", "exp_home_goals", "exp_away_goals",
            "model_version", "prior_strength", "generated_at_utc", "data_through_utc",
            "fixtures_source", "lock_reason", "forecast_made_at", "lock_commit", "_loaded_at",
        ]
    ]


def lock_commit(path):
    """The commit that added the file: its GitHub timestamp is the proof of lock time."""
    out = subprocess.run(
        ["git", "log", "--diff-filter=A", "--format=%H", "--", str(path)],
        cwd=ingest.REPO, capture_output=True, text=True, check=True,
    ).stdout.split()
    if not out:
        raise ValueError(f"{path} is not committed; commit locks before mirroring them")
    return out[-1]


def client():
    from google.cloud import bigquery

    project = os.environ.get("GCP_PROJECT")
    if not project:
        raise SystemExit("GCP_PROJECT is not set")
    bq = bigquery.Client(project=project, location=os.environ.get("BQ_LOCATION", "US"))
    bq.create_dataset(DATASET, exists_ok=True)
    return bq


def _load(bq, df, table, disposition, **config):
    from google.cloud import bigquery

    job_config = bigquery.LoadJobConfig(write_disposition=disposition, **config)
    bq.load_table_from_dataframe(df, f"{bq.project}.{DATASET}.{table}", job_config=job_config).result()
    print(f"{table}: {disposition} {len(df)} rows")


def _table_exists(bq, table):
    from google.api_core.exceptions import NotFound

    try:
        bq.get_table(f"{bq.project}.{DATASET}.{table}")
        return True
    except NotFound:
        return False


def load_results(bq, codes):
    loaded_at = pd.Timestamp.now(tz="UTC")
    for code in codes:
        raw = pd.read_csv(ingest.download_season(code), encoding="utf-8-sig")
        df = results_frame(raw, code, loaded_at)
        # One partition per season, overwritten by a load job (not DML, so it
        # also works in the BigQuery sandbox). Rerunning a season replaces it.
        if _table_exists(bq, "results"):
            _load(bq, df, f"results${df['season_start'].iloc[0]}", "WRITE_TRUNCATE")
        else:
            _load(bq, df, "results", "WRITE_APPEND", range_partitioning=_season_partitions())


def _season_partitions():
    from google.cloud import bigquery

    return bigquery.RangePartitioning(
        field="season_start", range_=bigquery.PartitionRange(start=2000, end=2100, interval=1)
    )


def load_fixtures(bq):
    fixtures = ingest.load_fixtures()
    fixtures["fixtures_source"] = fixtures.attrs["source"]
    fixtures["_loaded_at"] = pd.Timestamp.now(tz="UTC")
    _load(bq, fixtures, "fixtures", "WRITE_TRUNCATE")


def load_teams(bq):
    _load(bq, pd.read_csv(ingest.TEAMS_CSV), "teams", "WRITE_TRUNCATE")


def load_forecasts(bq):
    loaded = []
    if _table_exists(bq, "forecasts"):
        rows = bq.query(f"SELECT DISTINCT source_path FROM `{bq.project}.{DATASET}.forecasts`")
        loaded = [row.source_path for row in rows.result()]
    loaded_at = pd.Timestamp.now(tz="UTC")
    new = new_forecast_files(ingest.REPO / "forecasts", loaded)
    if not new:
        print("forecasts: nothing new")
        return
    df = pd.concat([forecasts_frame(p, lock_commit(p), loaded_at) for p in new], ignore_index=True)
    _load(bq, df, "forecasts", "WRITE_APPEND")  # append-only: never truncate this table


def main(argv):
    if not argv or argv[0] not in ("results", "fixtures", "teams", "forecasts"):
        raise SystemExit(__doc__)
    bq = client()
    if argv[0] == "results":
        load_results(bq, argv[1:] or ingest.COMPLETED_SEASONS + [ingest.CURRENT_SEASON])
    elif argv[0] == "fixtures":
        load_fixtures(bq)
    elif argv[0] == "teams":
        load_teams(bq)
    else:
        load_forecasts(bq)


if __name__ == "__main__":
    main(sys.argv[1:])

import pandas as pd

from pipeline import ingest, load_bq

NOW = pd.Timestamp("2026-11-26T00:00:00Z")


def test_results_frame_keeps_dbt_columns_and_nulls_missing_odds():
    raw = pd.DataFrame(
        {"Date": ["01/08/2026"], "Time": ["15:00"], "HomeTeam": ["Arsenal"],
         "AwayTeam": ["Chelsea"], "FTHG": [2], "FTAG": [1], "AvgCH": [1.8], "Extra": ["x"]}
    )
    out = load_bq.results_frame(raw, "2627", NOW)
    assert list(out.columns) == load_bq.RESULTS_COLS + ["season_code", "season_start", "_loaded_at"]
    assert out.loc[0, "FTHG"] == "2" and out.loc[0, "AvgCH"] == "1.8"
    assert pd.isna(out.loc[0, "PSCH"])
    assert out.loc[0, "season_start"] == 2026


def test_results_frame_rejects_missing_required_column():
    raw = pd.DataFrame({"Date": ["01/08/2026"]})
    try:
        load_bq.results_frame(raw, "2627", NOW)
    except ValueError as error:
        assert "missing column" in str(error)
    else:
        raise AssertionError("expected ValueError")


def test_new_forecast_files_skips_loaded_and_tables():
    files = load_bq.new_forecast_files(ingest.REPO / "forecasts", ["forecasts/2026-27/round-06.csv"])
    names = [p.name for p in files]
    assert "round-06.csv" not in names
    assert "round-07.csv" in names and "retro-round-01.csv" in names
    assert not any("table" in n for n in names)


def test_forecasts_frame_has_one_schema_for_whole_and_retro_locks():
    season = ingest.REPO / "forecasts" / "2026-27"
    whole = load_bq.forecasts_frame(season / "round-06.csv", "abc", NOW)
    retro = load_bq.forecasts_frame(season / "retro-round-01.csv", "abc", NOW)
    assert list(whole.columns) == list(retro.columns)
    assert whole["lock_reason"].isna().all()
    assert (retro["lock_reason"] == "retrospective").all()
    assert (whole["source_path"] == "forecasts/2026-27/round-06.csv").all()
    assert (whole["forecast_made_at"] < whole["kickoff_utc"]).all()


def test_lock_commit_finds_the_adding_commit():
    sha = load_bq.lock_commit(ingest.REPO / "forecasts" / "2026-27" / "round-11.csv")
    assert sha.startswith("1933fca")


def test_airflow_season_list_matches_ingest():
    import importlib.util

    spec = importlib.util.spec_from_file_location("common", ingest.REPO / "orchestration/include/common.py")
    common = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(common)
    assert common.SEASONS == ingest.COMPLETED_SEASONS + [ingest.CURRENT_SEASON]

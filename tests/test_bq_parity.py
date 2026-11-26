"""The dbt marts must agree with the Python pipeline. Skipped without GCP_PROJECT."""

import os

import pandas as pd
import pytest

from pipeline import ingest

pytestmark = [
    pytest.mark.bq,
    pytest.mark.skipif(not os.environ.get("GCP_PROJECT"), reason="GCP_PROJECT not set"),
]


@pytest.fixture(scope="module")
def bq():
    from pipeline.load_bq import client

    return client()


def query(bq, sql):
    return bq.query(sql.format(p=bq.project)).to_dataframe()


def test_mart_rps_matches_scores_csv(bq):
    scores = pd.read_csv(ingest.REPO / "forecasts" / "scores.csv").dropna(subset=["rps_model"])
    mart = query(bq, "SELECT match_id, rps_model, rps_bookmaker FROM `{p}.fulltime.mart_forecast_accuracy`")
    merged = scores.merge(mart, on="match_id", suffixes=("", "_dbt"), validate="1:1")
    assert len(merged) == len(scores)
    assert (merged["rps_model"] - merged["rps_model_dbt"]).abs().max() < 1e-9
    book = merged.dropna(subset=["rps_bookmaker"])
    assert (book["rps_bookmaker"] - book["rps_bookmaker_dbt"]).abs().max() < 1e-9


def test_fct_matches_counts_match_ingest(bq):
    history = ingest.load_history()
    dbt = query(bq, "SELECT season, COUNT(*) AS n FROM `{p}.fulltime.fct_matches` GROUP BY season")
    assert dict(zip(dbt["season"], dbt["n"])) == history["season"].value_counts().to_dict()

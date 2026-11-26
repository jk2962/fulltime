"""Shared settings for the Fulltime DAGs. GitHub Actions is the only locker:
nothing here writes to forecasts/."""

import logging
import os
from datetime import timedelta

import requests

REPO = "/usr/local/airflow/include/fulltime"
DBT = f"dbt {{cmd}} --project-dir {REPO}/dbt --profiles-dir {REPO}/dbt"
# Same list as pipeline/ingest.py (COMPLETED_SEASONS + CURRENT_SEASON); kept
# literal so DAG parsing does not import pandas.
SEASONS = ["2021", "2122", "2223", "2324", "2425", "2526", "2627"]
CURRENT = SEASONS[-1]


def alert(context):
    """Post a failed task to Slack, or log it when no webhook is configured."""
    ti = context["task_instance"]
    text = f":rotating_light: Fulltime {ti.dag_id}.{ti.task_id} failed: {ti.log_url}"
    url = os.environ.get("SLACK_WEBHOOK_URL")
    if not url:
        logging.error("%s (SLACK_WEBHOOK_URL not set)", text)
        return
    requests.post(url, json={"text": text}, timeout=10)


DEFAULT_ARGS = {
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
    "retry_exponential_backoff": True,
    "on_failure_callback": alert,
}

"""Manual: reload every season (one mapped task each, retried on its own),
then rebuild all dbt models from scratch."""

from datetime import datetime

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import dag

from include.common import DBT, DEFAULT_ARGS, REPO, SEASONS


@dag(schedule=None, start_date=datetime(2026, 11, 1), catchup=False,
     default_args=DEFAULT_ARGS, tags=["fulltime"])
def fulltime_backfill():
    seasons = BashOperator.partial(task_id="load_season", cwd=REPO).expand(
        bash_command=[f"python -m pipeline.load_bq results {code}" for code in SEASONS]
    )
    others = [
        BashOperator(task_id=f"load_{name}", cwd=REPO, bash_command=f"python -m pipeline.load_bq {name}")
        for name in ("teams", "fixtures", "forecasts")
    ]
    build = BashOperator(task_id="dbt_build", bash_command=DBT.format(cmd="build --full-refresh --exclude tag:alarm"))
    [seasons, *others] >> build


fulltime_backfill()

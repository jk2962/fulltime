"""Hourly: refresh the warehouse from the sources and git, rebuild dbt, and
alert if a fixture is under 2h from kickoff without a locked forecast."""

from datetime import datetime

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import dag

from include.common import CURRENT, DBT, DEFAULT_ARGS, REPO


@dag(schedule="17 * * * *", start_date=datetime(2026, 11, 1), catchup=False,
     default_args=DEFAULT_ARGS, max_active_runs=1, tags=["fulltime"])
def fulltime_hourly():
    def py(task_id, args):
        return BashOperator(task_id=task_id, cwd=REPO, bash_command=f"python -m pipeline.load_bq {args}")

    loads = [py("load_results", f"results {CURRENT}"), py("load_fixtures", "fixtures"),
             py("load_teams", "teams"), py("load_forecasts", "forecasts")]
    freshness = BashOperator(task_id="dbt_source_freshness", bash_command=DBT.format(cmd="source freshness"))
    build = BashOperator(task_id="dbt_build", bash_command=DBT.format(cmd="build --exclude tag:alarm"))
    # No retries: a missed lock is urgent, and retrying cannot fix it.
    missed_kickoff = BashOperator(task_id="missed_kickoff_alarm", retries=0,
                                  bash_command=DBT.format(cmd="test --select tag:alarm"))
    loads >> freshness >> build >> missed_kickoff


fulltime_hourly()

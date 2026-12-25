"""The weekly run. Every step is a plain command that can also be run by hand, and can be run twice safely."""
from datetime import datetime, timedelta
from airflow.sdk import dag
from airflow.providers.standard.operators.bash import BashOperator

RUN = 'cd /opt/gap && /home/airflow/steps/bin/python -X utf8 -m pipeline.'


@dag(schedule='0 5 * * 1', start_date=datetime(2026, 12, 21), catchup=False, max_active_runs=1,
     params={'years': '', 'full': False}, tags=['kosovo', 'trade'],
     default_args={'retries': 2, 'retry_delay': timedelta(minutes=5), 'execution_timeout': timedelta(minutes=40)}, doc_md=__doc__)
def import_gap():
    step = lambda name, command: BashOperator(task_id=name, bash_command=RUN + command)
    fetch = step('fetch_and_check', "fetch {{ '--full' if params.full else '' }} {{ '--years ' + params.years if params.years else '' }}")
    load = step('load', 'load')
    model = step('model_and_test', 'model')
    rank = step('rank', 'rank')
    publish = step('publish', 'publish')
    fetch >> load >> model >> rank >> publish


import_gap()

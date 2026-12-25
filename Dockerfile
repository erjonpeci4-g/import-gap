FROM apache/airflow:slim-3.4.1-python3.12
# The steps run in their own environment, so dbt and Airflow never fight over package versions.
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir psycopg2-binary asyncpg && python -m venv /home/airflow/steps && /home/airflow/steps/bin/pip install --no-cache-dir -r /tmp/requirements.txt

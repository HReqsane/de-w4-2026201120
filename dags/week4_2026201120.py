from datetime import datetime, timedelta
import sys
from pathlib import Path

from airflow import DAG
from airflow.operators.python import PythonOperator

REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from src.extract import extract_date
from src.transform import transform_date
from src.load import load_gold

default_args = {
    "owner": "2026201120",
    "retries": 3,
    "retry_delay": timedelta(seconds=15),
}

with DAG(
    dag_id="week4_2026201120",
    default_args=default_args,
    start_date=datetime(2026, 11, 1),
    schedule="@daily",
    catchup=False,
    tags=["de-w4", "2026201120"],
) as dag:

    def _extract(ds: str, **context):
        bronze_dir = extract_date(ds)
        context["ti"].xcom_push(key="bronze_dir", value=bronze_dir)

    def _transform(ds: str, **context):
        _, gold_file = transform_date(ds)
        context["ti"].xcom_push(key="gold_file", value=gold_file)

    def _load(ds: str, **context):
        gold_file = context["ti"].xcom_pull(task_ids="transform", key="gold_file")
        load_gold(gold_file)

    t_extract = PythonOperator(task_id="extract", python_callable=_extract)
    t_transform = PythonOperator(task_id="transform", python_callable=_transform)
    t_load = PythonOperator(task_id="load", python_callable=_load)

    t_extract >> t_transform >> t_load

import sqlite3
from pathlib import Path
import pandas as pd

from src.logging_setup import get_logger

logger = get_logger("load")

DDL = """
CREATE TABLE IF NOT EXISTS gold_sensor_daily (
    sensor TEXT NOT NULL,
    day TEXT NOT NULL,
    avg_temperature REAL NOT NULL,
    max_pm25 REAL NOT NULL,
    pm25_gt_35_hours INTEGER NOT NULL,
    PRIMARY KEY (sensor, day)
);
"""

UPSERT_SQL = """
INSERT INTO gold_sensor_daily (sensor, day, avg_temperature, max_pm25, pm25_gt_35_hours)
VALUES (?, ?, ?, ?, ?)
ON CONFLICT(sensor, day) DO UPDATE SET
    avg_temperature = excluded.avg_temperature,
    max_pm25 = excluded.max_pm25,
    pm25_gt_35_hours = excluded.pm25_gt_35_hours;
"""


def load_gold(gold_file: str, db_path: str = "gold/warehouse_2026201120.db") -> int:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(gold_file)
    records = [
        (
            str(r["sensor"]),
            str(r["day"]),
            float(r["avg_temperature"]),
            float(r["max_pm25"]),
            int(r["pm25_gt_35_hours"]),
        )
        for _, r in df.iterrows()
    ]

    conn = sqlite3.connect(db_path)
    try:
        with conn:
            conn.execute(DDL)
            conn.executemany(UPSERT_SQL, records)
            total = conn.execute("SELECT COUNT(*) FROM gold_sensor_daily").fetchone()[0]
    finally:
        conn.close()

    logger.info("LOAD_UPSERT_DONE file=%s upserted=%s total_gold_rows=%s", gold_file, len(records), total)
    return total

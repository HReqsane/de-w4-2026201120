import json
from pathlib import Path
import pandas as pd

from src.logging_setup import get_logger

logger = get_logger("transform")


def transform_date(
    date_str: str,
    bronze_root: str = "bronze",
    silver_root: str = "silver",
    gold_root: str = "gold",
):
    src_dir = Path(bronze_root) / date_str
    rows = []
    for p in sorted(src_dir.glob("page_*.json")):
        payload = json.loads(p.read_text(encoding="utf-8"))
        rows.extend(payload.get("items") or [])

    df = pd.DataFrame(rows)
    if df.empty:
        raise ValueError(f"No records found in {src_dir}")

    df["sensor"] = df["sensor"].astype(str)
    df["city"] = df["city"].astype(str)
    df["ts_utc"] = pd.to_datetime(df["ts"], utc=True)
    df["day"] = df["ts_utc"].dt.strftime("%Y-%m-%d")
    df["hour"] = df["ts_utc"].dt.floor("h")
    df["temp_c"] = pd.to_numeric(df["temp_c"], errors="coerce")
    df["pm25"] = pd.to_numeric(df["pm25"], errors="coerce")
    df = df.dropna(subset=["sensor", "day", "temp_c", "pm25"])

    silver_dir = Path(silver_root) / f"date={date_str}"
    silver_dir.mkdir(parents=True, exist_ok=True)
    silver_file = silver_dir / "readings.parquet"
    df.to_parquet(silver_file, index=False)

    hourly = (
        df.groupby(["sensor", "day", "hour"], as_index=False)["pm25"]
        .max()
        .assign(exceeds_35=lambda x: (x["pm25"] > 35.0).astype(int))
    )
    exceed_hours = (
        hourly.groupby(["sensor", "day"], as_index=False)["exceeds_35"]
        .sum()
        .rename(columns={"exceeds_35": "pm25_gt_35_hours"})
    )

    gold_df = (
        df.groupby(["sensor", "day"], as_index=False)
        .agg(
            avg_temperature=("temp_c", "mean"),
            max_pm25=("pm25", "max"),
        )
        .merge(exceed_hours, on=["sensor", "day"], how="left")
    )
    gold_df["pm25_gt_35_hours"] = gold_df["pm25_gt_35_hours"].fillna(0).astype(int)

    gold_dir = Path(gold_root) / f"date={date_str}"
    gold_dir.mkdir(parents=True, exist_ok=True)
    gold_file = gold_dir / "gold_sensor_daily.parquet"
    gold_df.to_parquet(gold_file, index=False)

    logger.info("TRANSFORM_DONE date=%s silver_rows=%s gold_rows=%s", date_str, len(df), len(gold_df))
    return str(silver_file), str(gold_file)

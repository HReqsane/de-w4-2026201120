# Həftə 4 Hesabatı — 2026201120

- **API:** `mock_api_w4.py` (`http://localhost:8000/v1/readings`), şəhər: **Bakı**, sensor sayı: **3** (`S33-1` və digər 2 sensor).
- **Arxitektura:** Bronze (JSON) → Silver (Parquet, `pyarrow`) → Gold (Parquet + SQLite `gold_sensor_daily`, `ON CONFLICT` upsert).
- **Backfill:** `2026-11-01` – `2026-11-07` aralığı uğurla emal olundu; cəmi **21 sətir** (`7 × 3`).
- **Etibarlılıq və idempotentlik:** `2026-11-04` və `2026-11-05`-də `HTTP 503` xətaları exponential backoff + jitter ilə bərpa edildi. `2026-11-03` təkrar yükləndikdə `total_gold_rows` dəyişmədi (9).
- **Airflow qeydi:** `dags/week4_2026201120.py` yaradıldı və AST sintaksis yoxlamasından keçdi. Windows PowerShell mühitində Apache Airflow və WSL2 quraşdırılmadığı üçün backfill birbaşa Python modulları ilə icra edildi.

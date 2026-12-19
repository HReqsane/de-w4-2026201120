# Texniki Qərarlar (DECISIONS.md)

1. **Səhifələmənin dayanması:** API cavabında `total_pages` olmadığı üçün boş `items` və ya `len(items) < per_page` halında dövr dayandırılır.
2. **Retry strategiyası:** `429` (`Retry-After` nəzərə alınmaqla), `5xx` və şəbəkə xətaları üçün exponential backoff + jitter tətbiq olundu.
3. **Parquet mühərriki:** Python 3.8 Windows mühitində `pyarrow` quraşdırıldı.
4. **Upsert açarı:** `gold_sensor_daily(sensor, day)` üzərində `PRIMARY KEY` və `ON CONFLICT DO UPDATE` istifadə edilərək idempotentlik təmin olundu.

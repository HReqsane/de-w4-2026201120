import json
import random
import time
from pathlib import Path
from typing import Dict, Generator, Optional, Tuple
import urllib.error
import urllib.request

from src.logging_setup import get_logger

logger = get_logger("extract")

BASE_URL = "http://localhost:8000/v1/readings"


def _parse_retry_after(headers) -> Optional[float]:
    if not headers:
        return None
    val = headers.get("Retry-After")
    if not val:
        return None
    try:
        return max(0.0, float(val))
    except ValueError:
        return None


def fetch_page_with_retry(
    date_str: str,
    page: int,
    per_page: int = 20,
    timeout: float = 10.0,
    max_retries: int = 6,
    base_delay: float = 0.5,
    max_delay: float = 16.0,
) -> Dict:
    url = f"{BASE_URL}?date={date_str}&page={page}&per_page={per_page}"
    attempt = 0
    total_attempts = 0
    max_sleep_seen = 0.0

    while True:
        total_attempts += 1
        try:
            req = urllib.request.Request(url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status = resp.getcode()
                payload = json.loads(resp.read().decode("utf-8"))
                logger.info(
                    "REQ_OK date=%s page=%s status=%s attempts=%s max_sleep=%.2fs",
                    date_str, page, status, total_attempts, max_sleep_seen,
                )
                return payload
        except urllib.error.HTTPError as e:
            code = e.code
            retry_after = _parse_retry_after(e.headers)
            if code == 429:
                logger.warning("HTTP_429 date=%s page=%s retry_after=%s", date_str, page, retry_after)
            elif code in (500, 502, 503, 504):
                logger.warning("HTTP_%s date=%s page=%s", code, date_str, page)
            else:
                logger.error("HTTP_FATAL date=%s page=%s status=%s", date_str, page, code)
                raise

            if attempt >= max_retries:
                raise RuntimeError(f"Max retries exceeded for {date_str} page={page} (last={code})")

            exp_delay = min(max_delay, base_delay * (2 ** attempt))
            jitter = random.uniform(0.0, exp_delay * 0.5)
            sleep_for = max(retry_after or 0.0, exp_delay + jitter)
            max_sleep_seen = max(max_sleep_seen, sleep_for)
            attempt += 1
            logger.info("RETRY date=%s page=%s attempt=%s sleep=%.2fs", date_str, page, attempt, sleep_for)
            time.sleep(sleep_for)
        except (urllib.error.URLError, TimeoutError) as e:
            logger.warning("NET_ERR date=%s page=%s err=%s", date_str, page, e)
            if attempt >= max_retries:
                raise
            exp_delay = min(max_delay, base_delay * (2 ** attempt))
            sleep_for = exp_delay + random.uniform(0.0, exp_delay * 0.5)
            max_sleep_seen = max(max_sleep_seen, sleep_for)
            attempt += 1
            time.sleep(sleep_for)


def iter_pages(date_str: str, per_page: int = 20) -> Generator[Tuple[int, Dict], None, None]:
    page = 1
    while True:
        data = fetch_page_with_retry(date_str=date_str, page=page, per_page=per_page)
        items = data.get("items") or []
        if not items:
            break
        yield page, data
        if len(items) < per_page:
            break
        page += 1


def extract_date(date_str: str, bronze_root: str = "bronze", per_page: int = 20) -> str:
    out_dir = Path(bronze_root) / date_str
    out_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for page, payload in iter_pages(date_str=date_str, per_page=per_page):
        out_file = out_dir / f"page_{page}.json"
        out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        count += 1
    logger.info("EXTRACT_DONE date=%s pages=%s dir=%s", date_str, count, out_dir)
    return str(out_dir)


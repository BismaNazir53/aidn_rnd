from __future__ import annotations
import csv
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Dict, Optional
from logging_config import logger

CSV_PATH = Path("waiting_list.csv")
HEADERS = ["mobile_number", "body", "status", "first_added_at_utc", "last_try_at_utc"]

def _ensure_file() -> None:
    if not CSV_PATH.exists():
        with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=HEADERS)
            w.writeheader()

def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

def read_all() -> List[Dict[str, str]]:
    _ensure_file()
    with CSV_PATH.open("r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def write_all(rows: List[Dict[str, str]]) -> None:
    _ensure_file()
    with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=HEADERS)
        w.writeheader()
        for r in rows:
            w.writerow({h: r.get(h, "") for h in HEADERS})

def upsert_waiting(mobile_number: str, body: str) -> None:
    """
    Add/update a waiting entry:
      - if exists: update body + last_try_at_utc
      - else: append new with status='waiting'
    """
    try:
        rows = read_all()
        updated = False
        now = _utc_now()
        for r in rows:
            if r.get("mobile_number") == mobile_number:
                r["body"] = body
                r["status"] = "waiting"
                r["last_try_at_utc"] = now
                updated = True
                break
        if not updated:
            rows.append({
                "mobile_number": mobile_number,
                "body": body,
                "status": "waiting",
                "first_added_at_utc": now,
                "last_try_at_utc": now,
            })
        write_all(rows)
        logger.info(f"[waiting_csv] queued mobile={mobile_number}")
    except Exception as e:
        logger.error(f"[waiting_csv] error upserting waiting row: {e}")

def remove_mobile(mobile_number: str) -> None:
    try:
        rows = read_all()
        rows = [r for r in rows if r.get("mobile_number") != mobile_number]
        write_all(rows)
        logger.info(f"[waiting_csv] removed mobile={mobile_number}")
    except Exception as e:
        logger.error(f"[waiting_csv] error removing row: {e}")

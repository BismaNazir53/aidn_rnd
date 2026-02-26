# waiting_list_retry.py
import asyncio
from logging_config import logger

from waiting_csv import read_all, remove_mobile
from is_user_active_within_minutes import is_user_active_within_minutes
from db import get_db_conn
from send_alert import send_whatsapp_message

# python waiting_list_retry.py

RETRY_MINUTES = 30

async def process_waiting_once():
    db = await get_db_conn()
    rows = read_all()
    if not rows:
        logger.info("[waiting_retry] waiting_list.csv is empty")
        return

    # iterate a copy; we’ll update the file per result
    for r in rows[:]:
        mobile = r.get("mobile_number", "")
        body = r.get("body", "")
        if not mobile or not body:
            remove_mobile(mobile)
            continue

        # skip if still active within 10m
        if await is_user_active_within_minutes(db, mobile, minutes=10):
            logger.info(f"[waiting_retry] still active (<10m), keep waiting mobile={mobile}")
            continue

        # try to send now
        res = await send_whatsapp_message(mobile, body)
        if res and res.get("success") == 1:
            # success → drop from CSV
            remove_mobile(mobile)
        else:
            logger.info(f"[waiting_retry] send failed/queued again mobile={mobile} msg={res.get('message') if res else 'n/a'}")
            # keep in CSV; nothing else to do (will retry next cycle)

async def main():
    while True:
        try:
            await process_waiting_once()
        except Exception as e:
            logger.error(f"[waiting_retry] unexpected error: {e}")
        # wait 30 minutes between attempts
        logger.info(f"[waiting_retry] sleeping {RETRY_MINUTES} minutes")
        await asyncio.sleep(RETRY_MINUTES * 60)

if __name__ == "__main__":
    asyncio.run(main())

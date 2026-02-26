# features/cron/is_user_active_within_minutes.py
from time import time
import asyncio
from db import get_db_conn

SYSTEM_CATEGORIES = {"profile_reminder", "daily_tips", "blood_test_alert"}

async def is_user_active_within_minutes(db, mobile_number: str, minutes: int = 720) -> bool:
    """
    True  -> user is active (last non-system message < minutes)
    False -> user is not active (safe to send)
    """
    try:
        doc = await db["users"].find_one(
            {"mobile_number": mobile_number},
            {"last_message.message_category": 1, "last_message.timestamp": 1}
        )
        if not doc:
            return False  # no user => not active

        last_msg = (doc.get("last_message") or {})
        category = last_msg.get("message_category")
        if category in SYSTEM_CATEGORIES:
            return False  # system-generated → treat as inactive

        ts_ms = last_msg.get("timestamp")
        if ts_ms is None:
            return False  # no timestamp => not active

        ts_ms = int(ts_ms)               # 13-digit ms per your schema
        now_ms = int(time() * 1000)
        return (now_ms - ts_ms) < (minutes * 60 * 1000)

    except Exception:
        return False  # on error, do not block sends

# simple test 
async def tester():
    db = await get_db_conn()
    mobile_number = "+923321870878"
    is_user_active = await is_user_active_within_minutes(db, mobile_number=mobile_number, minutes=10)
    print("Is User Active?", is_user_active)

if __name__ == "__main__":
    asyncio.run(tester())
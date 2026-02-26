from datetime import datetime, timedelta, UTC
import asyncio
from pathlib import Path
import sys

from db import get_db_conn
from send_alert import send_whatsapp_message
from logging_config import logger

try:
    from store_message import store_new_message

except ImportError:
    # for single file run
    project_root = Path().resolve()
    sys.path.append(str(project_root))
    from .store_message import store_new_message


# --- Alert Definitions ---
alerts = {
    "1d": {
        "field": "alert_1d_sent",
        "after": timedelta(days=1),
        "message": "🩺 Reminder: It's been 1 day since you uploaded your blood test."
    },
    "1w": {
        "field": "alert_1w_sent",
        "after": timedelta(weeks=1),
        "message": "🧪 It's been 1 week since your blood test upload."
    },
    "3w": {
        "field": "alert_3w_sent",
        "after": timedelta(weeks=3),
        "message": "📊 3 weeks have passed since your blood test was uploaded."
    }
}


# --- Cron Job Logic ---
async def check_and_send_blood_test_alerts():
    logger.info("Checking and sending blood test alerts")

    db_conn = await get_db_conn()
    now = datetime.now(UTC)

    for label, alert in alerts.items():
        threshold_unix_ms = int((now - alert["after"]).timestamp() * 1000)
        field_to_set = alert["field"]

        query = {
            "timestamp": {"$lt": threshold_unix_ms},
            field_to_set: {"$ne": True},
        }

        async for doc in db_conn["blood_tests"].find(query):
            phone = doc.get("mobile_number")
            if not phone:
                continue

            try:
                # 1) Send the alert
                await send_whatsapp_message(phone, alert["message"])

                # 2) Mark alert sent on the blood test doc
                await db_conn["blood_tests"].update_one(
                    {"_id": doc["_id"]},
                    {"$set": {field_to_set: True}}
                )
                logger.info(f"Sent {label} alert to {phone}")

                # 3) --- Persist alert as a message ---
                #    Resolve user_id by mobile number
                user_doc = await db_conn["users"].find_one({"mobile_number": phone}, {"_id": 1})
                if not user_doc:
                    logger.warning(f"No user found for phone {phone}; skipping message persistence.")
                    continue

                user_id = str(user_doc["_id"])

                #    Ensure conversation exists
                conv_doc = await db_conn["conversations"].find_one({"user_id": user_id}, {"_id": 1})
                if not conv_doc:
                    ins = await db_conn["conversations"].insert_one({
                        "user_id": user_id,
                        "conversation_type": "server_user",
                        "timestamp": threshold_unix_ms  # or int(time() * 1000), either is fine
                    })
                    conversation_id = str(ins.inserted_id)
                else:
                    conversation_id = str(conv_doc["_id"])

                #    Store the alert message; category = "blood_test", type = "answer" (server pushed)
                await store_new_message(
                    db_conn=db_conn,
                    conversation_id=conversation_id,
                    msg=alert["message"],
                    msg_type="answer",
                    msg_category="blood_test_alert",
                    sender_id="server",
                    receiver_id=user_id,
                    user_id=user_id,
                    sender_role="server"
                )
                # ------------- end message persistence -------------

            except Exception as e:
                logger.error(f"Failed to send {label} alert to {phone}: {e}")


# --- Main Entry ---
if __name__ == "__main__":
    asyncio.run(check_and_send_blood_test_alerts())
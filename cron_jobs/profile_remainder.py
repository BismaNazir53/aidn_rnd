from time import time
from bson import ObjectId
from db import get_db_conn
from send_alert import send_whatsapp_message
from logging_config import logger
from pathlib import Path
import sys

try:
    from store_message import store_new_message

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))
    from .store_message import store_new_message

REMINDER_INTERVAL_DAYS = 3
REMINDER_INTERVAL_MS = REMINDER_INTERVAL_DAYS * 24 * 60 * 60 * 1000  # in ms

REMINDER_MESSAGE_TEMPLATE = (
    "👋 Hey! You're almost there on your health profile!\n\n"
    "🎯 Progress so far: {score}%\n"
    "{status_messages}\n\n"
    "Type 'Ask AIDN' to Complete your profile to unlock personalized health tips! 💡"
)

async def check_and_send_profile_reminders():
    db = await get_db_conn()
    now_ms = int(time() * 1000)
    cutoff_ms = now_ms - REMINDER_INTERVAL_MS

    async for user in db["users"].find({
        "profile_score": {"$lt": 100},
        "$or": [
            {"last_profile_reminder": {"$lt": cutoff_ms}},
            {"last_profile_reminder": {"$exists": False}},
        ]
    }):
        
        user_id = str(user["_id"])
        phone = user["mobile_number"]
        score = user.get("profile_score", 0)
        onboarded = user.get("on_boarded", False)
        health_goal = user.get("health_goal_set", False)

        missing = []
        if score == 0:
            missing.append("🧩 Accept the Terms and conditions (+30%)")
        if not onboarded:
            missing.append("🧩 Complete Onboarding (+40%)")
        if not health_goal:
            missing.append("🏆 Set Your Health Goals (+30%)")

        status_messages = "\n".join(missing) if missing else "You're doing great! Just a little more to finish."

        message = REMINDER_MESSAGE_TEMPLATE.format(
            score=score,
            status_messages=status_messages
        )

        try:
            # send
            await send_whatsapp_message(phone, message)

            # persist reminder as a message
            conv_doc = await db["conversations"].find_one({"user_id": user_id}, {"_id": 1})
            if not conv_doc:
                ins = await db["conversations"].insert_one({
                    "user_id": user_id,
                    "conversation_type": "server_user",
                    "timestamp": now_ms
                })
                conversation_id = str(ins.inserted_id)
            else:
                conversation_id = str(conv_doc["_id"])

            await store_new_message(
                db_conn=db,
                conversation_id=conversation_id,
                msg=message,
                msg_type="question",
                msg_category="profile_reminder",
                sender_id="server",
                receiver_id=user_id,
                user_id=user_id,
                sender_role="server"
            )

            await db["users"].update_one(
                {"_id": ObjectId(user_id)},
                {"$set": {"last_profile_reminder": now_ms}}
            )
            logger.info(f"Reminder sent to {phone}")

        except Exception as e:
            logger.error(f"Failed to send reminder to {phone}: {e}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(check_and_send_profile_reminders())
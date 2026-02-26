from pathlib import Path
import sys
import asyncio
import random
from datetime import datetime, timezone
import traceback
from time import time as curr_time

try:
    from db import get_db_conn
    from logging_config import logger
    from send_alert import send_whatsapp_message
    from health_tip_modal import HealthTip
    from store_message import store_new_message

except ImportError:
    # for single file run
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from db import get_db_conn
    from logging_config import logger
    from send_alert import send_whatsapp_message
    from health_tip_modal import HealthTip
    from store_message import store_new_message


# Each tip has a category, and each category has 5 emoji options
CATEGORY_EMOJIS = {
    "energy":    ["⚡", "💪", "☀️", "🚀", "💥"],
    "sleep":     ["🌙", "😴", "🛌", "🌌", "💤"],
    "nutrition": ["🥗", "🥑", "🍎", "🥕", "🫐"],
    "stress":    ["🧘", "😌", "🌿", "🕊️", "🫖"],
    "fitness":   ["🏋️", "🏃", "🤸", "🚴", "🧗"]
}


async def daily_tips():
    try:
        db_conn = await get_db_conn()

        # Fetch user data
        users = await db_conn["users"].find({}, {
            "mobile_number": 1,
            "first_name": 1,
            "last_name": 1,
            "created_at": 1
        }).to_list(None)

        logger.info(f"Total users fetched: {len(users)}")

        # Fetch all tips and count them
        tips_list = await db_conn["daily_health_tips"].find({}, {"_id": 0}).to_list(length=None)
        
        tips = {tip['day_number']: HealthTip(**tip) for tip in tips_list}
        
        total_tips = len(tips)  # Dynamic tip count
        logger.info(f"Total tips fetched: {total_tips}")

        if total_tips == 0:
            logger.warning("No tips found in database. Exiting.")
            return

        for user in users:
            created_at = user.get("created_at")
            user_id = str(user.get("_id", ""))
            mobile_number = user.get("mobile_number")
            username = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip()

            if not created_at:
                logger.warning(f"User {mobile_number} has no created_at field. Skipping.")
                continue

            # Calculate days since signup
            created_at_ts = created_at / 1000   # Convert ms → seconds
            now_ts = datetime.now(timezone.utc).timestamp()
            day_diff = int((now_ts - created_at_ts) // 86400)

            # Cycle tips dynamically based on total_tips
            day_number = (day_diff % total_tips) + 1

            logger.info(f"User: {mobile_number} | Created At: {created_at} | Day #: {day_number}")
            
            # Get tip for that day
            tip = tips.get(day_number)
            if not tip:
                logger.warning(f"No tip found for day number {day_number}")
                continue

            # Pick a random emoji for the tip's category
            emoji_choices = CATEGORY_EMOJIS.get(tip.category.lower(), [])
            category_emoji = random.choice(emoji_choices) if emoji_choices else ""

            # Build message
            message_body = (
                f"*Hey, {username}! 😊*\n\n"
                f"*{category_emoji} Daily Health Action*\n\n"
                f"{tip.message}"
            )

            # Send via WhatsApp
            await send_whatsapp_message(mobile_number, message_body)

            # maintain daily tips in conversation history
            conversation_id_doc = await db_conn["conversations"].find_one({"user_id": user_id}, {"_id": 1})
            
            conversation_id = None        
            
            if not conversation_id_doc:
                # create new conversation
                new_conversation = await db_conn["conversations"].insert_one(
                    {
                        "user_id": user_id,
                        "conversation_type": "server_user",
                        "timestamp": int(curr_time() * 1000)
                    }
                )
                conversation_id = new_conversation.inserted_id
            else:
                conversation_id = str(conversation_id_doc.get("_id"))

            await store_new_message(
                db_conn=db_conn,
                conversation_id=conversation_id,
                msg=message_body,
                msg_type="question",
                msg_category="daily_tips",
                sender_id="server",
                receiver_id=user_id,
                user_id=user_id,
                sender_role="server",
                store_as_last=True
            )


    except Exception as e:
        logger.error(f"Error while sending daily tip: {e}\n{traceback.format_exc()}")


async def tester():
    await daily_tips()


if __name__ == "__main__":
    asyncio.run(tester())
    
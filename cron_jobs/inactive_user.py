"""
Send health tips, and facts, if user is inactive for more than 24 hours
"""

import json
import random
import asyncio
from time import time
from db import get_db_conn
from logging_config import logger
from send_alert import send_whatsapp_message


# Sample health tips
HEALTH_TIPS = [
    "Drink at least 8 cups of water today! 💧",
    "Take a 10-minute walk after meals 🚶‍♂️",
    "Eat something green today 🥦",
    "Your mental health matters. Pause. Breathe. Reset. 🌿",
    "Stretch your body after waking up to improve circulation.",
    "Avoid screens 1 hour before bedtime for better sleep. 😴",
    "Swap soda for sparkling water with lemon.",
    "Add a handful of nuts to your snack — great for heart health. ❤️",
    "Take 3 deep breaths and relax your shoulders.",
    "Eat slowly and mindfully — it helps digestion and reduces overeating.",
    "Stand up and stretch every 30 minutes if you’re working at a desk.",
    "Try to get 7–9 hours of quality sleep tonight.",
    "Replace white bread with whole grain bread. 🌾",
    "Drink a glass of water before every meal.",
    "Laugh out loud — it’s great for your immune system!",
    "Add chia seeds to your breakfast for fiber and omega-3s.",
    "Take the stairs today instead of the elevator.",
    "Write down 3 things you're grateful for today.",
    "Limit added sugar — try fruit if you're craving sweets. 🍓",
    "Connect with a loved one — call or text them today.",
    "Listen to your favorite music and dance for 5 minutes.",
    "Start your morning with a stretch and a smile.",
    "Get some sunlight — even 10 minutes can boost your mood.",
    "Meditate or close your eyes for 2 minutes to reset.",
    "Try a new fruit or vegetable today. 🍍",
    "Don't skip meals — fuel your body regularly.",
    "End your day with a relaxing tea instead of caffeine. ☕",
    "Do 10 squats while brushing your teeth 🦷🏋️‍♂️",
    "Pack a healthy snack for when hunger strikes later.",
    "Replace negative self-talk with encouragement. 💬",
    "Practice good posture — it affects energy and mood.",
    "Chew your food thoroughly before swallowing.",
    "Make your plate colorful — more veggies, more nutrients!",
    "Set a daily step goal and track your movement.",
    "Avoid mindless snacking while watching screens.",
    "Get creative — journal, draw, doodle, or play music.",
    "Don’t forget to smile — it’s contagious and uplifting!",
    "Wash your hands frequently to stay healthy. 🧼",
    "Try going tech-free for an hour today.",
    "Take care of your mind like you care for your body."
]


async def check_inactive_users_and_notify():

    try:
        ms_timestamp_24_hours = 24 * 60 * 60 * 1000
        now_ms = int(time() * 1000)
        db_conn = await get_db_conn()
        user_details = await db_conn["users"].find(
                                            {},
                                            {
                                                "_id": 0, 
                                                "mobile_number": 1, 
                                                "first_name": 1, 
                                                "last_name": 1, 
                                                "last_message.timestamp": 1, 
                                                "created_at": 1
                                            }
                                        ).to_list(None)

        for user in user_details:
            
            last_message_timestamp = None

            # use created at timestamp, for new user, who are inactive
            if not user.get("last_message", None):
                last_message_timestamp = user["created_at"]

            else:
                last_message_timestamp = user["last_message"]["timestamp"]

            if now_ms - last_message_timestamp  <= ms_timestamp_24_hours:

                logger.info(f"User: {user["mobile_number"]} was inactive for more than 24 hours")
                logger.info(f"Sending follow up tips and tricks")
                mobile_number = user["mobile_number"]
                username = f"{user.get('first_name', '')} {user.get("last_name", "")}"
                
                if mobile_number == "+923180464326":
                    import pdb; pdb.set_trace()
                    # message_body = f"Hey {username.strip()}\n\n*Tip of the Day:*\n\n{random.choice(HEALTH_TIPS)}"
                    message_body = ""
                        
                    content_variables = json.dumps({
                        "username": username.strip(),
                        "tip": random.choice(HEALTH_TIPS)
                    })

                    await send_whatsapp_message(mobile_number, message_body, "HXe9e4a7df2e174cf26ff4d853902ee691", content_variables)
                    
    except Exception as e:
        logger.error(f"Error while sending inactive raminders to user: {e}")


async def tester():
    await check_inactive_users_and_notify()


if __name__ == "__main__":
    asyncio.run(tester())
# send_alert.py
from logging_config import logger
from twlilio_client import twilio_client, twilio_phone
from db import get_db_conn
from is_user_active_within_minutes import is_user_active_within_minutes
from waiting_csv import upsert_waiting


async def send_whatsapp_message(mobile_number: str, body: str, content_template: str | None = None, content_variables: str = ''):
    logger.info(f"Sending new message using whatsapp")
    try:
        # ------ NEW: simple guard ------
        db = await get_db_conn()
        is_active = await is_user_active_within_minutes(db, mobile_number, minutes=10)
        if is_active:
            # queue into CSV and do not send
            upsert_waiting(mobile_number, body)
            logger.info(f"User active within 10m; queued to waiting_list.csv (no send) mobile={mobile_number}")
            return {"success": 0, "message": "User active within 10m; queued"}

        
        temp_kwargs = {
            "from_": f"whatsapp:{twilio_phone}",
            "to": f"whatsapp:{mobile_number}"
        }

        if content_template:
            temp_kwargs["content_sid"] =  content_template
            # Fill in variables for the template as JSON
            temp_kwargs["content_variables"] = content_variables
        
        else:
            temp_kwargs["body"] =  body

        message_response = twilio_client.messages.create(**temp_kwargs)
        logger.info("Message send successfully")
        return {"success": 1, "message": "Message send successfully", "data": {"sid": message_response.sid}}

    except Exception as e:
        logger.error(f"Error sending msg: {e}")
        return {"success": 0, "message": f"Error sending msg: {e}"}

if __name__ == "__main__":
    pass

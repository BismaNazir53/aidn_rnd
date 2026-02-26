from pathlib import Path
import sys
import asyncio
from fastapi.responses import JSONResponse
from time import time as curr_time
from random import randint

try:
    from models.response import Response
    from models.auth_user import OtpLogin
    from db import get_db_conn
    from logging_config import logger
    from models.twilio import TwilioMessage
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker


except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from db import get_db_conn
    from models.auth_user import OtpLogin
    from logging_config import logger
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from models.twilio import TwilioMessage


async def generate_otp_function_worker(payload: OtpLogin) -> Response:
    """
    Generate a 6-digit OTP, store it in Mongo with 5-min TTL, and send via Twilio.
    """
    logger.info(f"working on generating and sending OTP")
    mobile = payload.mobile_number
    
    try:
        db_conn = await get_db_conn()

        # check if user exists in users collection
        user_exists = await db_conn["users"].find_one({"mobile_number": mobile}, {"_id": 1})

        if not user_exists:
            logger.warning(f"User not exist")
            return Response(message="No user exists with the contact number")

        # 1) Generate code
        otp_code = f"{randint(0, 999999):06d}"  # zero-padded 6 digits
        
        # 5 minutes in milliseconds
        # 5 mins expiry time
        FIVE_MINUTES_MS = 5 * 60 * 1000
        expires_at: int = int(curr_time() * 1000) + FIVE_MINUTES_MS

        # 2) Store/upsert in `otps` collection
        await db_conn["otps"].update_one(
            {"mobile_number": mobile},
            {
                "$set": {
                    "otp": otp_code,
                    "expires_at": expires_at
                }
            },
            upsert=True
        )

        # 3) Send via Twilio (WhatsApp)
        message_body = f"This is the System Generated OTP for login to one5 Health.\n Kindly do not share it with anyone\n{otp_code}"
        # new_message = TwilioMessage(message=message_body, mobile_number=payload.mobile_number)
        content_variables={
            "1": f"{otp_code}",
        }
        content_sid = "HXb727bfc1bc2fd5eeac0299a5da6d8482"
        # send_otp_message_response: Response = await send_whatsapp_msg_worker(payload.mobile_number, message_body, content_variables=content_variables, content_sid=content_sid)
        send_otp_message_response: Response = await send_whatsapp_msg_worker(payload.mobile_number, message_body)

        if send_otp_message_response.success:
            logger.info(f"OTP sent to mobile number successfully")
            return Response(success=1, message="OTP Generated and sent to user successfully")
        
        return send_otp_message_response

    except Exception as e:
        exception_response = Response()
        exception_response.message = f"Error while generating and sending OTP: {e}"
        exception_response.error_code = "06"
        logger.error(exception_response.message)
        return exception_response


async def generate_otp_function(payload: OtpLogin) -> JSONResponse:
    logger.info(f"Generating and sending OTP")

    try:
        generate_otp_response: Response = await generate_otp_function_worker(payload)
        if generate_otp_response.success:
            return JSONResponse(content=generate_otp_response.model_dump(), status_code=200)
        
        return JSONResponse(content=generate_otp_response.model_dump(), status_code=400)

    except Exception as e:
        generate_otp_response.message = f"Error sending message: {e}"
        generate_otp_response.error_code = "02"
        logger.error(generate_otp_response.message)
        return JSONResponse(content=generate_otp_response.model_dump(), status_code=500)


if __name__ == "__main__":
    # user = OtpLogin(mobile_number="+923180464326")
    user = OtpLogin(mobile_number="+923044114049", otp="008455")

    response = asyncio.run(generate_otp_function(user))
    print(response.status_code)
    print(response.body)

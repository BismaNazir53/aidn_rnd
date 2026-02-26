from pathlib import Path
import sys
import asyncio
from fastapi.responses import JSONResponse

try: 
    from models.response import Response
    from logging_config import logger
    from db import get_db_conn
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from utils.whatsapp_msgs import quick_menu
    from models.doctor_outbound import DoctorOutboundRequest
    from models.response import Response
    from utils.get_conversation_id import get_conversation_id
    from utils.quick_menu_check import quick_menu_existance_check

except ImportError:
    # for single file run
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from logging_config import logger
    from db import get_db_conn
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from utils.whatsapp_msgs import quick_menu
    from models.doctor_outbound import DoctorOutboundRequest
    from models.response import Response
    from utils.get_conversation_id import get_conversation_id  
    from utils.quick_menu_check import quick_menu_existance_check


file_error_code = "POST_DOCTOR_MESSAGE"


async def post_doctor_outbound_function_worker(payload: DoctorOutboundRequest) -> Response:
    """
    Worker: does the real work and returns a `Response` model (not a JSONResponse).
    """
    logger.info("Working on posting doctor's message to the patient")
    resp = Response()

    try:
        db_conn = await get_db_conn()

        # 1) Resolve user by mobile number
        user = await db_conn["users"].find_one({"mobile_number": payload.mobile_number})
        if not user:
            logger.error(f"[doctor_outbound] No user for mobile {payload.mobile_number}")
            resp.message = "User not found for provided mobile number"
            return resp

        user_id = str(user["_id"])

        # 2) Ensure conversation id (or use provided)
        # conversation_id = payload.conversation_id or await _ensure_conversation(db_conn, user_id)

        conversation_id = payload.conversation_id

        if not conversation_id: 
            conversation_id_response: Response = await get_conversation_id(user_id, db_conn)
            if not conversation_id_response.success:
                logger.info(f"No previous conversation found for the user id")
                return conversation_id_response
            
            conversation_id = conversation_id_response.data["conversation_id"]

        msg_body = payload.message
       
        # 3) Compose final text
        ask_aidn_check = await quick_menu_existance_check(conversation_id, user_id,db_conn)
        if ask_aidn_check.success and not ask_aidn_check.data.get("ask_aidn_exists", False):  
            logger.info("Appending quick menu to doctor msg")
            msg_body = f"{payload.message}{quick_menu}"
        
        logger.info(f"doctor message: {msg_body}")
        logger.info(f"doctor: {payload}")
        # 4) Send via existing Twilio worker (sender_role = doctor)
        tw_resp = await send_whatsapp_msg_worker(
            payload.mobile_number,
            msg_body,
            conversation_id=conversation_id,
            msg_type="question",
            msg_category=payload.message_category,
            sender_id=payload.doctor_id,
            sender_role="doctor",
            receiver_id=user_id,
            user_id=user_id,
            db_conn=db_conn,
            store_as_last=True
        )

        if not tw_resp.success:
            resp.message = tw_resp.message or "Failed to send via WhatsApp"
            return resp

        # 5) Success
        resp.success = 1
        resp.data = {
            "conversation_id": conversation_id,
            "user_id": user_id,
            "twilio_sid": tw_resp.data.get("sid") if isinstance(tw_resp.data, dict) else None
        }
        return resp

    except Exception as e:
        logger.exception(f"[doctor_outbound] Failed to send doctor message: {e}")
        resp.message = f"Failed to send: {e}"
        return resp


async def post_doctor_outbound_function(payload: DoctorOutboundRequest) -> JSONResponse:
    """
    JSONResponse wrapper:
    - Calls the worker (which returns a Response model)
    - Sets 200 on success, 400 on handled failure, 500 on unexpected crash
    """
    logger.info("posting doctor outbound message")

    try:
        worker_resp: Response = await post_doctor_outbound_function_worker(payload)
        status_code = 200 if worker_resp.success else 400
        return JSONResponse(content=worker_resp.model_dump(), status_code=status_code)

    except Exception as e:
        logger.error(f"[{file_error_code}] Unexpected error: {e}")
        # Safe default JSON body on hard crash
        return JSONResponse(
            content=Response(message=f"Unexpected error: {e}").model_dump(),
            status_code=500
        )

# Optional: Test Runner
if __name__ == "__main__":
    async def _demo():
        # Dry-run locally
        payload = DoctorOutboundRequest(
            mobile_number="+12345550000",
            doctor_id="66cf...abc",               # auth/_id
            message="Hi! Quick check-in about your latest labs.",
            message_category="doctor_outbound",
            conversation_id=None                  # or existing conv id
        )
        resp = await post_doctor_outbound_function(payload)
        print(resp.status_code)
        print(resp.body)

    asyncio.run(_demo())
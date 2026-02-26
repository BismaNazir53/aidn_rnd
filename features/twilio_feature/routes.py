from fastapi import APIRouter, Form, Request
from models import response
from .send_whatsapp_msg import send_whatsapp_msg_function
from models.twilio import TwilioMessage
from utils.decorators import verify_twilio_signature
from .receive_whatsapp_message import receive_whatsapp_message_function
from logging_config import logger

router = APIRouter()


@router.post("/send")
async def send_whatsapp_message(payload: TwilioMessage):
    return await send_whatsapp_msg_function(payload)


@router.post("/receive")
# @verify_twilio_signature
async def receive_whatsapp(request: Request):
    form = await request.form()
    From = form.get("From")
    Body = form.get("Body")
    NumMedia = int(form.get("NumMedia", 0))
    MediaUrl0 = form.get("MediaUrl0")
    MediaContentType0 = form.get("MediaContentType0")

    message = TwilioMessage(mobile_number=From.replace("whatsapp:", ""), message=Body)
    logger.info(f"NumMedia:{NumMedia}, MediaUrl0:{MediaUrl0}, MediaContentType0:{MediaContentType0}")
    if NumMedia > 0 and MediaUrl0 and MediaContentType0:
        
        message.media_url = MediaUrl0
        message.media_type = MediaContentType0
        logger.info(f"message:{message}")
        if MediaContentType0.startswith("image/"):
            message.media_type = "image"

        elif MediaContentType0 == "application/pdf":
            message.media_type = "pdf"

        elif MediaContentType0.startswith("audio/"):
            message.media_type = "voice_note"
            logger.info(f"message vn:{message}")
            # return await receive_whatsapp_vn(MediaUrl0=MediaUrl0, MediaContentType0=MediaContentType0, message=message)
        else:
            message.media_type = "unsupported_media"

    else:
        message.media_type = "text"

    logger.info(f"end message:{message}")
    return await receive_whatsapp_message_function(message)


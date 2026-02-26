import asyncio
import sys
from pathlib import Path
import traceback
from fastapi.responses import Response as FastAPIResponse

try:
    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from utils.store_new_message import store_new_message

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from utils.store_new_message import store_new_message


async def ask_question_menu_selection(curr_user: dict, conversation_id: str, db_conn) -> Response:
    logger.info("Handling ask question menu selection")

    try:
        # import pdb; pdb.set_trace()
        user_id = curr_user["_id"]
        username = curr_user.get("full_name", "") 
        # reply with a standard QA bot
        reply_response = f"Hello {username} 👋!\n\n How can I assist you with your health and wellness journey today? Whether you have questions about symptoms, lifestyle changes, or just looking for some guidance, I'm here to help. 😊"
        
        await store_new_message(conversation_id=conversation_id, msg=reply_response,
                                msg_type="question", msg_category="health_question",
                                sender_id="server", sender_role="server",
                                receiver_id=user_id, user_id=user_id,
                                db_conn=db_conn,
                                store_as_last=True,
                            )
        
        return_rely = {"reply": FastAPIResponse(content=get_xml_response(f"{reply_response}{quick_menu}"), media_type="application/xml")}
        return Response(success=1, data=return_rely)
  
    except Exception as e:
        exception_response = Response(message=f"Error while handling the menu response {e}", error_code="6")
        tb_str = traceback.format_exc()
        logger.error(f"{exception_response.message}--{exception_response.error_code}\n{tb_str}")
        return exception_response



#################################### file level testing #############################################
async def tester():
    pass


if __name__ == "__main__":
    asyncio.run(tester())
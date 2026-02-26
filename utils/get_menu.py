import asyncio
import sys
from pathlib import Path
from time import time
from fastapi.responses import Response as FastAPIResponse
from bson import ObjectId
try:
    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from features.openai_feature.manage_thread import create_thread
    from features.openai_feature.manage_thread import delete_thread
    from models.user_threads import UserThread
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from features.twilio_feature.handle_onboarding.menu_selection import onboarding_menu_selection
    from models.twilio import TwilioMessage
except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from features.openai_feature.manage_thread import create_thread
    from features.openai_feature.manage_thread import delete_thread
    from models.user_threads import UserThread
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from features.twilio_feature.handle_onboarding.menu_selection import onboarding_menu_selection
    from models.twilio import TwilioMessage

async def check_user_onboarded(curr_user: dict, db_conn) -> Response:
    """
    Check if user is onboarded
    """
    logger.info(f"Checking if user is onboarded")

    try:
        user_id = curr_user["_id"]
        user = await db_conn["users"].find_one({"_id": ObjectId(str(user_id))}, {"on_boarded": 1})
        if user and user.get("on_boarded", False):
            logger.info("User is onboarded")
            return Response(success=1, message="User is onboarded")
        else:
            logger.info("User is not onboarded")
            return Response(success=0, message="User is not onboarded")
    except Exception as e:
        exception_response = Response(message=f"Error checking if user is onboarded: {e}")
        logger.error(f"Error checking if user is onboarded: {e}")
        return exception_response
    

async def send_menu(curr_user: dict, db_conn, conversation_id: str, mobile_number: str = "", refresh_tokens=False) -> Response:
    
    logger.info(f"Sending the menu")

    try:
        menu: str = main_menu_string
        user_id = curr_user.get("_id")
        # is_onboarded =  curr_user.get("on_boarded")

        onboarded_response: Response = await check_user_onboarded(curr_user, db_conn)
        curr_message = TwilioMessage(message="startonboarding", mobile_number=mobile_number)
        if not onboarded_response.success:
            return await onboarding_menu_selection(curr_user, conversation_id, curr_message, db_conn)
        # if onboarded_response.success:
        # if is_onboarded:
        #     logger.info(f"User is already onboarded, sending menu without onboard option")
        #     menu = menu_without_onboarding_string.replace("Hey there 👋", f"Hey {curr_user.get("first_name")} 👋")

        # send successful onboarding congrats to user with menu after sending recap
        asyncio.create_task(
            send_whatsapp_msg_worker(
                mobile_number, menu,
                sender_role="server", receiver_id=user_id, 
                msg_category="menu", msg_type="answer", user_id=user_id,
                sender_id="server", conversation_id=conversation_id,
                db_conn=db_conn,
                store_as_last=True,
            )
        )
        
        # get all user threads from DB and reset them, if no threads found create new threads for health question and onboarding
        curr_users_all_threads = await db_conn["threads"].find({"user_id": user_id }).to_list(length=None)

        # if no threads found, create new threads for the user
        if not curr_users_all_threads:
            simple_thread_response: Response = await create_thread(type_="simple", user_info=None)
            if not simple_thread_response.success:
                return Response(
                    success=1,
                    data={
                        "reply": FastAPIResponse(content=get_xml_response(f"We are sorry for the inconvience, Our service is currently down, thanks!{quick_menu}"), media_type="application/xml")
                    }
                )
            simple_thread = simple_thread_response.data["thread_id"]
            simple_thread_object = UserThread(user_id=user_id, thread_id=simple_thread, thread_type="simple")
            await db_conn["threads"].insert_one(simple_thread_object.model_dump())
            return Response(success=1)
        
        if refresh_tokens:
            # delete old threads every time user move to menu
            # now_ms = int(time() * 1000)
            for user_thread in curr_users_all_threads:

                await delete_thread(user_thread.get("thread_id"))
                    
                new_thread_response: Response = await create_thread(type_=user_thread.get("thread_type"), user_info="")
                
                if not new_thread_response.success:
                    return Response(
                        success=1,
                        data={
                            "reply": FastAPIResponse(content=get_xml_response(f"We are sorry for the inconvience, Our service is currently down, thanks!{quick_menu}"), media_type="application/xml")
                        }
                    )
                
                new_thread = new_thread_response.data["thread_id"]

                await db_conn["threads"].update_one(
                    {"_id": user_thread["_id"]},
                    {"$set": {
                                "thread_id": new_thread,
                                "updated_at": int(time() * 1000)
                            }
                    }
                )
                
        return Response(success=1)
        
    except Exception as e:
        exception_response = Response(message=f"Error sending the menu: {e}")
        logger.error(f"Error sending the menu: {e}")
        return exception_response


if __name__ == "__main__":
    pass    

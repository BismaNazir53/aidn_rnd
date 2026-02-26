import asyncio
import sys
from pathlib import Path
from time import time
import traceback
from fastapi.responses import Response as FastAPIResponse
from motor.motor_asyncio import AsyncIOMotorDatabase

try:
    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from utils.store_new_message import store_new_message
    from features.openai_feature.blood_assistant.report_deep_dive import handle_deep_dive
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from utils.store_new_message import store_new_message
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from features.openai_feature.blood_assistant.report_deep_dive import handle_deep_dive


async def handle_report_deep_dive(curr_msg: TwilioMessage, conversation_id: str, report_doc_id: str, user_id: str, db_conn: AsyncIOMotorDatabase):
    # go to context workflow
    logger.info("handling deep dive of the report")
    try:

        curr_thread: dict = await db_conn["threads"].find_one_and_update(
            {"user_id": user_id, "thread_type": "blood_test"},
            {"$set": {"updated_at": int(time() * 1000)}},
            projection={"thread_id": 1, "_id": 0}
        )
        user_thread = curr_thread.get("thread_id")

        deep_dive_response: Response = await handle_deep_dive(user_thread, curr_msg.message)

        if not deep_dive_response.success:
            logger.info("Unable to process deep dive on the report")
            await store_new_message(conversation_id=conversation_id, msg=service_unavailable,
                        msg_type="answer", msg_category="blood_test",
                        sender_id="server", sender_role="server",
                        receiver_id=user_id, user_id=user_id,
                        store_as_last=True, 
                        db_conn=db_conn
            )
            return Response(
                success=1,
                data={
                    "reply": FastAPIResponse(content=get_xml_response(service_unavailable), media_type="application/xml")
                }
            )
            
        assistant_response = deep_dive_response.data["assistant_response"]

        if "moving to support" in assistant_response:
            await db_conn["blood_tests"].update_one(
                {"_id": report_doc_id},
                {"$set": {"deep_dive": True}}
            )
            # conclude deep dive and move to support section
            assistant_response = "That's your complete analysis! 📊\n\nWhat would be most helpful right now?\n\n1️⃣ Explain any specific numbers in more detail\n2️⃣ Help prioritize which recommendations to start with  \n3️⃣ Discuss timeline for seeing improvements\n4️⃣ Set up reminders for your next test\n5️⃣ Something else?\nI'm here to make sure you feel confident about your next steps! 💪"


        logger.info(f"Sending deep dive responses: {len(assistant_response)}")
        
        asyncio.create_task(
            send_whatsapp_msg_worker(
                curr_msg.mobile_number, f"{assistant_response}{quick_menu}",
                conversation_id=conversation_id, msg_type="answer", 
                msg_category="blood_test", sender_id="server", 
                sender_role="server", receiver_id=user_id, 
                user_id=user_id, db_conn=db_conn,
                store_as_last=True,
            )
        )
        return Response(success=1)
        
    except Exception as e:
        tb_str = traceback.format_exc()
        exception_response = Response(message=f"Error while handling user's answer to question: {e}", error_code="10")
        logger.error(f"{exception_response.message}\n{tb_str}")
        return exception_response



#################################### file level testing #############################################
async def tester():

    # response = await upload_pdf_to_airtable(media_url="https://api.twilio.com/2010-04-01/Accounts/ACdc102c37053e60963c57e5f48c7db8d9/Messages/MMe68dac9f8f07cce146bd4250e5ef6fd1/Media/ME9318166f06d9c4b8d482e400cd952073")
    # print(response)
    # response = await get_binary_file("http://127.0.0.1:8000/files/sample_blood_report.pdf")


    # msg = TwilioMessage(message="", 
    #                     mobile_number="+923067494083",
    #                     media_content_type="application/pdf",
    #                     media_url="https://api.twilio.com/2010-04-01/Accounts/ACdc102c37053e60963c57e5f48c7db8d9/Messages/MM1e93b70cfd3426059a6f587042d4fcae/Media/ME03edbe9c125dc7731ba732ee32c76c88"
    #                     )
    # db_conn = await get_db_conn()
    # response = await handle_blood_test_analysis(
    #     user_id="686f914be607351d5b1ced56", 
    #     conversation_id="686f9154e607351d5b1ced57", 
    #     report_doc_id="687f43847c5e37d1f3ff4789", 
    #     db_conn=db_conn,
    #     mobile_number="+923067494083",
    # )
    # print(response)
    pass


if __name__ == "__main__":
    # message = TwilioMessage(message="I am having intense pain in chest with headache", mobile_number="+923067494083")
    # response = asyncio.run(handle_ask_question(message, "685a4a48416646735d014016","685a9d37768c2234233fffe0"))
    # print(response)

    asyncio.run(tester())
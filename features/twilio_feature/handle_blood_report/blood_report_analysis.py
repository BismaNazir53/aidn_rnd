import asyncio
import sys
from pathlib import Path
from time import time
import traceback
from motor.motor_asyncio import AsyncIOMotorDatabase
import json

try:
    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from features.openai_feature.blood_assistant.report_analysis import handle_analysis

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from features.openai_feature.blood_assistant.report_analysis import handle_analysis


async def handle_blood_test_analysis(mobile_number: str, report_doc_id: str, conversation_id: str, user_id: str, db_conn: AsyncIOMotorDatabase):

    logger.info(f"analyzing user's blood report and generating response")

    try:
        asyncio.create_task(
            send_whatsapp_msg_worker(
                mobile_number, f"{blood_report_analysis_instant_response}{quick_menu}",
                conversation_id=conversation_id, msg_type="answer", 
                msg_category="blood_test", sender_id="server", 
                sender_role="server", receiver_id=user_id, 
                user_id=user_id, db_conn=db_conn,
                store_as_last=True,
            )
        )

        # go to context workflow
        curr_thread: dict = await db_conn["threads"].find_one_and_update(
            {"user_id": user_id, "thread_type": "blood_test"},
            {"$set": {"updated_at": int(time() * 1000)}},
            projection={"thread_id": 1, "_id": 0}
        )

        user_thread = curr_thread.get("thread_id")
        context_response: Response = await handle_analysis(user_thread)
        if not context_response.success:

            asyncio.create_task(
                send_whatsapp_msg_worker(
                    mobile_number, service_unavailable,
                    conversation_id=conversation_id, msg_type="answer", 
                    msg_category="blood_test", sender_id="server", 
                    sender_role="server", receiver_id=user_id, 
                    user_id=user_id, db_conn=db_conn,
                    store_as_last=True,
                )
            )
            return Response(success=1)
        
        assistant_response: str = context_response.data["assistant_response"]
        
        cleaned_response = {}
        try:
            # clean and process response
            assistant_response = assistant_response.replace("```json", "")
            assistant_response = assistant_response.replace("```", "")
            
            cleaned_response: dict = json.loads(assistant_response)
        except:
            pass

        await db_conn["blood_tests"].update_one(
            {"_id": report_doc_id },
            {
                "$set": {"analysis": True, "analysis_report": assistant_response, "final_report": cleaned_response},
            }
        )
        delivery_confirmation_message = f"Your personalized blood analysis is ready! 🎉\n\nFor your privacy and security, I can deliver your detailed report in two ways:\n\n📱 *Send here in WhatsApp*\nQuick and convenient, but please know that WhatsApp messaging isn't HIPAA-compliant for health data\n\n📧 *Email my secure report*\nSent from our HIPAA-compliant system directly to your email - more secure for sensitive health information\n\nWhich would you prefer? Just reply:\n\n- *Here* for WhatsApp delivery\n- *Email* and I'll get your email address\n- *Cancel* to skip receiving the report for now"

        # send analysis message into 2 parts
        # 1st part
        asyncio.create_task(
            send_whatsapp_msg_worker(
                mobile_number, delivery_confirmation_message,
                conversation_id=conversation_id, msg_type="answer", 
                msg_category="blood_test", sender_id="server", 
                sender_role="server", receiver_id=user_id, 
                user_id=user_id, db_conn=db_conn,
                store_as_last=True,
            )
        )

        good_news = "\n".join(cleaned_response.get("already_optimal", []))
        key_opportunities = "\n".join(cleaned_response.get("optimization_opportunities", []))
        next_steps = "\n".join(cleaned_response.get("next_steps", []))

        medium_priority_markers = []
        high_priority_markers = []
        # get markers with medium and high priority
        biomarker_breakdown = cleaned_response.get("biomarker_breakdown", [])

        for marker in biomarker_breakdown:
            if marker.get("priority") in ["Medium", "Moderate"]:
                medium_priority_markers.append(
                    f"{marker.get("marker", "")}: {marker.get("assessment", "")}"
                )
            elif marker.get("priority") == "High":
                high_priority_markers.append(
                    f"{marker.get("marker", "")}: {marker.get("assessment", "")}"
                )


        final_analysis_message = f"Either way, here's a quick preview of what I found:\n\n🌟 *THE GOOD NEWS*: \n{good_news}\n\n *Improvements Required*: \n{"\n".join(medium_priority_markers)}\n *Critical*: \n{"\n".join(high_priority_markers)}\n⚡ *KEY OPPORTUNITIES*: \n{key_opportunities}\n🎯 *YOUR NEXT STEPS*: \n{next_steps}"

        # 2nd part
        await asyncio.sleep(1.5)
        asyncio.create_task(
            send_whatsapp_msg_worker(
                mobile_number, f"{final_analysis_message}{quick_menu}",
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
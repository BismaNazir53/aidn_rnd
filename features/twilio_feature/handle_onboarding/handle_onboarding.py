from pathlib import Path
import sys
import json
import asyncio
from time import time
from datetime import datetime
from bson import ObjectId
from fastapi.responses import Response as FastAPIResponse
import re
import os
from pathlib import Path
import traceback
import boto3
from botocore.exceptions import ClientError
try:
    from models.response import Response
    from db import get_db_conn
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from config import OpenAi
    from utils.store_new_message import store_new_message
    from features.openai_feature.onboarding_assistant import OnboardingAssistant
    from .onboarding_utils import store_onboarding_question_answer_pair, parse_assistant_reply
    from .create_mini_summaries import AIDNSummarizer
    


except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from db import get_db_conn
    from logging_config import logger
    from utils.whatsapp_msgs import *
    from models.twilio import TwilioMessage
    from features.twilio_feature.send_whatsapp_msg import send_whatsapp_msg_worker
    from config import OpenAi
    from utils.store_new_message import store_new_message
    from features.openai_feature.onboarding_assistant import OnboardingAssistant
    from onboarding_utils import store_onboarding_question_answer_pair
    from .create_mini_summaries import AIDNSummarizer

async def send_congrate_message(mobile_number: str, body: str, **kwargs):
    logger.info("Sending congrats message to user")
    delay: float = 2.0
    # wait for 2 seconds without blocking the loop
    await asyncio.sleep(delay)
    try:
        await send_whatsapp_msg_worker(mobile_number, body, **kwargs)
    except Exception as e:
        # make sure to catch/log any errors so the task doesn’t get cancelled silently
        logger.error(f"Congrats message sending failed: {e}")
        
async def get_onboarding_summary(onboarding_assistant, user_thread, conversation_id: str, user_id: str, db_conn):
    logger.info("Getting summary for DB")
    doc = await db_conn["onboarding"].find_one(
        {"user_id": user_id},
        {"questions": 1, "_id": 0})
    logger.info(f"Onboarding doc for user_id {user_id}: {doc}")
    message = (
            f'''This is user conversation between user and health assistant: {doc}
            1. Summarize all the conversation in onboarding flow provided above. Only return bullet points starting with "•" Don't miss any data, never assume any data
            2. Each point must be a short, complete sentence.
            3. Return plain text only.
            4. current date is {datetime.now().strftime("%d/%m/%Y %I:%M%p")}. If user has provided age, dob or any time related information, make sure to correctly calculate and update the age and time related information according to current date. For example if user said he is 30 years old in 2020, then currently he should be 34 years old, so update it to 34 years old in summary.
            5. You can't give data like this: 
                Below 3 points are example of wrong data format:
                • Stress level: Never felt stressed.
                •  Status: New user.
                •  Physical activity: Light physical activity.
            6. Always give data in this format:
            Example format:
            • [user name here] is a 24-year-old female.
            • She experiences headaches.
            • She performs light physical activity.
            • Her health goals are to manage headaches and improve overall well-being.
            • She is taking paracetamol for headaches, which provides some relief.
            '''
        )
    logger.info(f"Getting summary for DB with message:{message}")
    onboarding_assistant = OnboardingAssistant(OpenAi.api_key)
    response = await onboarding_assistant.create_onboarding_summary(message)
    logger.info(f"summary created:{response} type:{type(response)}")
    if not response.success:
        logger.error(f"{response.message}---{response.error_code}")
        # Reply with standard message, in case GPT is raising issues
        await store_new_message(conversation_id=conversation_id, msg=service_unavailable,
            msg_type="question", msg_category="summary_creation",
            sender_id="server", sender_role="server",
            receiver_id=user_id, user_id=user_id,
            db_conn=db_conn,
            store_as_last=True,
        )
        return Response(
            success=1,
            data={
                "reply": FastAPIResponse(content=get_xml_response(service_unavailable), media_type="application/xml")
            }
        )
    logger.info(f"{type(response)} response for creating summary: {response.data}")
    data = response.data['response'].output[0].content[0].text
    clean_text = re.sub(r"```json\s*|\s*```", "", data).strip()
    logger.info(f"clean_text:{clean_text}")
    summary_onboarding: dict = await db_conn["onboarding"].find_one_and_update(
        {"user_id": user_id},
        {"$set": {"summary": str(clean_text)}},
        projection={"summary": 1, "_id": 0}
    )
    
    
    logger.info(f"summary_onboarding:{clean_text}")
              
    return Response(
            success=1,
            data={
                "summary": clean_text
            }
        )

async def update_user_info(db_conn, user_id):

    try:
        doc = await db_conn["onboarding"].find_one(
        {"user_id": user_id},
        {"questions": 1, "_id": 0})
        logger.info(f"Onboarding doc for user_id {user_id}: {doc}")
        prompt = (
            "Extract the following fields from the user's answers:\n"
            "- full_name\n"
            "- alias\n"
            "- dob\n"
            "- age\n"
            "Return ONLY valid JSON in this structure:\n"
            "In whichever format the dob is provided, convert it to DD/MM/YYYY format.\n"
            "In alias field get alias only, even if user has provided full name in alias field, extract only the alias name. For example if user has provided alias as 'John, my friends call me Johnny', then extract only 'Johnny' as alias.\n Be intelligent to extract alias from any format."
            f"Correctly calculate age using dob and current date, current time is {datetime.now().strftime("%d/%m/%Y %I:%M%p")} and return it in years. Such that if a person is 34 years old, write it as 34.\n"
            "{ \"full_name\": \"\" , \"alias\": \"\", \"dob\": \"\", \"age\": \"\"}\n\n"
            f"User data: {doc}"

            
        )
        onboarding_assistant = OnboardingAssistant(OpenAi.api_key)
        response = await onboarding_assistant.get_user_profile_data_from_onboarding(prompt)
        logger.info(f"{type(response)} response for getting profile: {response.data}")
        data = response.data['response'].output[0].content[0].text
        clean_text = re.sub(r"```json\s*|\s*```", "", data).strip()
        data_dict = json.loads(clean_text)
        full_name = data_dict.get("full_name", "")
        alias = data_dict.get("alias", "")
        dob = data_dict.get("dob", "")
        age = data_dict.get("age", "")
        logger.info(f"Extracted user info - Full Name: {full_name}, Alias: {alias}, DOB: {dob}, Age: {age}  ")
        await db_conn["users"].update_one(
            {"_id": ObjectId(user_id)},
            {
                "$set": {
                    "full_name": full_name.title() if full_name else "",
                    "dob": dob,
                    "alias": alias,
                    "age": age,
                    "updated_at": int(time() * 1000)
                }
            }
        )
    
    except Exception as e:
        logger.error(f"Error in updating profile:{e}", exc_info=True) 
        exception_response = Response(message=f"Error in updating user proile information: {e}", error_code="12")
        await db_conn["onboarding_issues"].insert_one(exception_response.model_dump())

    return 

async def send_email(
    recipient: str,
    body_text: str,
    sender: str = "developer@systemheuristics.com"
):
    
    """
    Send a simple text email using AWS SES.
    Sender and recipient must be verified if SES is in sandbox.
    """
    # AWS_ACCESS_KEY_ID = 'AKIAUMJD7PI6FH7JCWTB'
    # AWS_SECRET_ACCESS_KEY= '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'
    AWS_DEFAULT_REGION = 'eu-north-1'

    subject = "Completed Onboarding Notification"
    ses = boto3.client("ses", AWS_DEFAULT_REGION)
    try:
        response = ses.send_email(
            Source=sender,
            Destination={
                "ToAddresses": [recipient]
            },
            Message={
                "Subject": {
                    "Data": subject,
                    "Charset": "UTF-8"
                },
                "Body": {
                    "Text": {
                        "Data": body_text,
                        "Charset": "UTF-8"
                    }
                }
            }
        )
        print("Email sent:", response["MessageId"])

    except ClientError as e:
        print("Email failed:", e.response["Error"]["Message"])
        logger.error(f"Email failed: %s {e.response["Error"]["Message"]}", exc_info=True)



async def send_onboarding_completion_email(user_id: str, db_conn):
    #Before sending email create mini summaries for user
    try:
        logger.info(f"Sending onboarding completion email after creating mini summaries for user_id: {user_id}")
        summarizer = AIDNSummarizer(OpenAi.api_key)
        await summarizer.initialize()
        response = await summarizer.generate_summary(user_id=user_id)
    
    except Exception as e:
        logger.error(f"Error in creating mini summaries for user:{user_id}: {e}")
    
    try:
        onboarding_doc = await db_conn["onboarding"].find_one(
            {"user_id": str(user_id)},
            {"_id": 1}
        )

        if not onboarding_doc:
            logger.error(f"No onboarding data found for user_id: {user_id}")
            return Response(
                success=0,
                message=f"No onboarding data found for user_id: {user_id}",
                error_code="ONBOARDING_NOT_FOUND"
            )

        onboarding_id = str(onboarding_doc["_id"])

        email_body = (
            f"Dear One5 Health,\n\n"
            f"Your patient has completed their pre-appointment consultation.\n\n"
            f"Onboarding ID: {onboarding_id}\n"
            f"User ID: {user_id}\n\n"
            f"You can access their summary here:\n"
            f"{os.getenv('APP_URL')}admin/patients/{user_id}?download_data=true\n\n"
            f"Best regards,\n"
            f"AIDN\n"
        )
        
        admin_doc = await db_conn["config"].find_one(
            {"admin_email": {"$exists": True}}
        )

        if not admin_doc or not admin_doc.get("admin_email"):
            logger.error("Admin email not found in config")
            return Response(
                success=0,
                message="Admin email not configured",
                error_code="ADMIN_EMAIL_MISSING"
            )
        for recepient_email in admin_doc["admin_email"]:

            await send_email(
                recipient=recepient_email,
                body_text=email_body
            )

        return Response(success=1, message="Onboarding completion email sent")

    except Exception as e:
        logger.exception("Error in sending onboarding completion email")
        return Response(
            success=0,
            message=f"Error in sending email for user_id: {user_id}",
            error_code="EMAIL_FAILURE"
        )

async def handle_onboarding(curr_msg: TwilioMessage, server_last_question: str, conversation_id: str, user_id: str, db_conn):

    #Update the answer field of the last object in questions array
    try:
        update_result = await db_conn["onboarding"].update_one(
            {"user_id": user_id},
            [{
                "$set": {
                    "questions": {
                        "$map": {
                            "input": {"$range": [0, {"$size": "$questions"}]}, "as": "i",
                            "in": {
                                "$let": {
                                    "vars": {"q": {"$arrayElemAt": ["$questions", "$$i"]}},
                                    "in": {
                                        "$cond": [
                                            {"$eq": ["$$i",
                                                {"$let": {
                                                    "vars": {"firstEmpty": {
                                                        "$indexOfArray": [
                                                            {"$map": {"input": "$questions", "as": "q",
                                                                "in": {"$or": [{"$eq":["$$q.answer",""]}, {"$not":["$$q.answer"]}]}}},
                                                            True
                                                        ]}},
                                                    "in": {"$cond": [{"$ne":["$$firstEmpty",-1]}, "$$firstEmpty", {"$subtract":[{"$size":"$questions"},1]}]}
                                                }}
                                            ]},
                                            {"question": "$$q.question", "category": "$$q.category", "label": "$$q.label",
                                            "answer": {"$concat": [{"$ifNull": ["$$q.answer",""]}, {"$cond":[{"$eq":["$$q.answer",""]},"","\n"]}, curr_msg.message]}},
                                            "$$q"
                                        ]
                                    }
                                }
                            }
                        }
                    }
                }
            }]
        )

        logger.info(f"analyzing user's answer and generating next question: {server_last_question},  {curr_msg}")
        
    except Exception as e:
        logger.error(f"Error storing answer to question in onboarding:{e}, user id:{user_id}")

    try:
        curr_thread: dict = await db_conn["threads"].find_one_and_update(
            {"user_id": user_id, "thread_type": "onboarding"},
            {"$set": {"updated_at": int(time() * 1000)}},
            projection={"thread_id": 1, "_id": 0}
        )
        user_thread = curr_thread.get("thread_id")

        logger.info(f"Getting onboarding_assistant")
        onboarding_assistant = OnboardingAssistant(OpenAi.api_key)
        await onboarding_assistant.load_or_create_assistant()
        # validate answer and return next question/same question if answer is not validated
        assistant_reply: Response = await onboarding_assistant.ask_question(question=curr_msg.message, type_="onboarding", thread_id=user_thread, user_id=user_id, db_conn=db_conn)
        logger.info(f"Getting out ask_question")
        if not assistant_reply.success:
            logger.error(f"{assistant_reply.message}---{assistant_reply.error_code}")
            # Reply with standard message, in case GPT is raising issues
            await store_new_message(conversation_id=conversation_id, msg=more_than_one_msg,
                msg_type="question", msg_category="onboarding",
                sender_id="server", sender_role="server",
                receiver_id=user_id, user_id=user_id,
                db_conn=db_conn,
                store_as_last=True,
            )
            return Response(
                success=1,
                data={
                    "reply": FastAPIResponse(content=get_xml_response(more_than_one_msg), media_type="application/xml")
                }
            )

        assistant_response = assistant_reply.data["reply"]
        
        logger.info(f"Full response: {assistant_response}")
        assistant_reply = await parse_assistant_reply(assistant_response)
        category = assistant_reply.get("category")
        label = assistant_reply.get("tag")
        question = assistant_reply.get("question")
        logger.info(f"Onboarding question: {question}")
        logger.info(f"Getting in store_onboarding_question_answer_pair:{assistant_response}")
        await store_onboarding_question_answer_pair(user_id=user_id, question=question, answer="", category=category, label=label, db_conn=db_conn)
        # check if question is a valid json, means the onboarding is complete
        onboarding_completed: dict | None = None
        logger.info(f"onboarding_completed:{onboarding_completed}")
        try:
            logger.info("Checking if onboarding is completed")

            if category =="end":
                logger.info("onboarding ended")
                await db_conn["users"].update_one(
                    {"_id": ObjectId(user_id)}, 
                    {
                        "$set": {
                            "on_boarded": True, 
                            "updated_at": int(time() * 1000)
                            },
                        "$inc": {
                            "profile_score": 40
                        }
                    }
                )
                asyncio.create_task( update_user_info(db_conn, user_id)) 
                background_task = asyncio.create_task(
                    get_onboarding_summary(onboarding_assistant, user_thread, conversation_id, user_id, db_conn)
                )
                #send email of completed onboarding but before sending email create mini summaries
                asyncio.create_task(
                    send_onboarding_completion_email(user_id, db_conn)
                )
                await onboarding_assistant.delete_thread(user_thread)
                await db_conn["threads"].delete_one({"thread_id": user_thread})  
    
                
        except Exception as e:
            logger.error(f"Error in Ending the onboarding properly:{e} \n{traceback.format_exc()}")
            pass

        # final_response = question.lstrip(",“”").rstrip(",“”")
        if question:
            question = question.replace("“", "").replace("”", "").replace('"', "")

        if category =="end":
            msg_category = "health_conversation_companion"
        else:
            msg_category = "onboarding"
         # send assistant response
        asyncio.create_task(
            send_whatsapp_msg_worker(
                curr_msg.mobile_number, f"{question}",
                conversation_id=conversation_id, msg_type="question", 
                msg_category=msg_category, sender_id="server", 
                sender_role="server", receiver_id=user_id, 
                user_id=user_id, db_conn=db_conn,
                store_as_last=True
            )
        )
        logger.info(f"storing question and answer to onboarding collection")
        
        
        logger.info(f"storing answer {curr_msg.message} to messages")
        
       
        return Response(success=1)
        
    except Exception as e:
        exception_response = Response(message=f"Error while handling user's answer to question: {e}", error_code="10")
        logger.error(exception_response.message)
        # log exception to onboarding_logs collection
        await db_conn["onboarding_issues"].insert_one(exception_response.model_dump())

        return exception_response


#################################### file level testing #############################################
async def tester2():
    db_conn = await get_db_conn()
    user_id = "69771f999a1bbe083626b9e2"
    await update_user_info(db_conn, user_id)
    # conversation_id = "6952481eecc8b288718d61ac"
    # curr_msg = TwilioMessage(message="heyghbe", mobile_number="+923104050226")
    # # await send_onboarding_completion_email(user_id, db_conn)
    # await handle_onboarding(curr_msg=curr_msg, server_last_question= "wed", conversation_id=conversation_id, user_id=user_id, db_conn=db_conn)
    # user_thread = "thread_vPRWnAqKRfK9zWAoyBeqcl26"
    # conversation_id = "6952481eecc8b288718d61ac"
    # # msg = TwilioMessage(message="4", mobile_number="+923104050226")
    # medical_assistant = MedicalAssistant(OpenAi.api_key)
    # print("medical_assistant", medical_assistant)
    # await medical_assistant.load_or_create_assistant()
    # r = await get_summary(medical_assistant, user_thread, conversation_id, user_id, db_conn)
    
    # print("r",r)
async def tester():

    db_conn = await get_db_conn()
    onboarding_assistant = OnboardingAssistant(OpenAi.api_key)
    user_id = "699cb9b587bc1300657d7dd8"
    await get_onboarding_summary(onboarding_assistant, "", "conversation_id", user_id, db_conn)
    
    

if __name__ == "__main__":
    
    # msg = TwilioMessage(message="yes", mobile_number="+923067494083")
    # # response = asyncio.run(reply_whatsapp_msg(msg))
    # response = asyncio.run(onboarding_menu_selection("hgakjhgajh", "fakjghannanbg", msg))
    # print(response)
    asyncio.run(tester())

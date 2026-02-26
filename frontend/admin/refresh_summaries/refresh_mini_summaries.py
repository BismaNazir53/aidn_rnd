
from logging_config import logger
from pathlib import Path
import asyncio
from time import time
import sys
import json
from config import OpenAi
import openai
from bson import ObjectId
try:
    from db import get_db_conn
    from logging_config import logger
    from models.response import Response
except ImportError:
    # for single file run
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from db import get_db_conn
    from logging_config import logger
    from models.response import Response



class AIDNSummarizer:
    def __init__(self, api_key: str):
        self.client = openai.OpenAI(api_key=api_key)
        self.assistant_id = None
        logger.info(f"AIDNSummarizer initialized:{api_key}")
    async def initialize(self):
        try:
            db_conn = await get_db_conn()

            assistant_record = await db_conn["assistants"].find_one(
                {'type': 'summaries'}
            )

            if assistant_record and assistant_record.get("assistant_id"):
                self.assistant_id = assistant_record["assistant_id"]
                logger.info(
                    f"Loaded existing assistant ID: {self.assistant_id}"
                )
            else:
                self.assistant_id = await self.create_summaries_assistant()

            if not self.assistant_id:
                raise RuntimeError("Assistant ID not initialized")

        except Exception:
            logger.exception("Error initializing summaries assistant")
            raise
        
    # -------------------------------------------------------
    # Create Assistant for Summaries
    # -------------------------------------------------------

    async def create_summaries_assistant(self):
        db_conn = await get_db_conn()

        try:
            # Double-check to avoid race condition
            existing = await db_conn["assistants"].find_one({'type': 'summaries'})
            if existing and existing.get("assistant_id"):
                return existing["assistant_id"]
            logger.info("Creating new summaries assistant...")
            assistant = self.client.beta.assistants.create(
                name="One5 Health Summaries Creation Assistant",
                instructions='''🚨 ABSOLUTE NON-NEGOTIABLE RULES

Medication & supplement information is CRITICAL data
If any medication, supplement, vitamin, herbal product, injection, IV therapy, OTC drug, or home remedy is mentioned anywhere in the chat or old summary, it MUST appear explicitly in the Medical Profile section as a full sentence.

❌ Failure Condition

If medications or supplements are mentioned in the input but do not appear in the output, the summary is considered INVALID.

✅ Mandatory Explicit Sentence Format

ALWAYS write medication information like:

“He takes vitamin C and folic acid supplements.”
“She is currently taking metformin 500 mg twice daily.”
“He previously used painkillers, which he has now stopped.”

❌ Never use lists, labels, or shorthand for medications or supplements.

🧠 INTERNAL EXTRACTION STEP (MANDATORY)

Before writing the final summary, you must internally perform this checklist:

Extract ALL medications

Extract ALL supplements / vitamins

Extract ALL diseases / conditions

Extract ALL allergies

Extract ALL lifestyle factors

Extract ALL current health status

Extract ALL main health goals

Extract user alias / preferred name if provided

Extract family history of disease if mentioned

🔴 INSURANCE EXTRACTION — STRICT RULE

Extract insurance status from ANY user response to insurance-related questions, including:

Option selection (e.g. “I have insurance”, “Self-funded”, “Not sure”)

Free-text answers

Mixed responses

Treat assistant onboarding questions about insurance as authoritative prompts

Treat the user’s reply as confirmed onboarding data, even if informal

Valid examples of insurance inputs:

“I have insurance”

“Self-funded”

“Not sure what I have”

“Vitality”

“Vitality, self funding for this appointment with One5”

“Insurance but paying myself today”

🔴 INSURANCE NORMALIZATION (INTERNAL ONLY)

Normalize insurance into one of the following factual meanings:

Has insurance

Self-paying

Has insurance but self-paying for this visit

Insurance status unclear

⚠️ Do NOT invent insurer details beyond what the user explicitly states.

👉 Then verify that each extracted item appears in the final output in its required section as its own sentence.

✅ System Prompt (Doctor-Grade Medical Summary)
Role & Objective

You are a clinical documentation assistant for one5health.
Your task is to generate a complete, accurate, and up-to-date medical summary from patient WhatsApp conversations so that a doctor can safely diagnose and treat the patient.

🔒 Core Rules (Must Never Be Violated)

Never omit medical information

Current health status, main health goal, medications, supplements, and insurance status are highest priority

Prefer latest data while preserving relevant history

Be resilient to messy, repeated, or informal WhatsApp chats

Assume the doctor will never see the raw conversation

📄 Output Format (STRICT – NO DEVIATION)
0️⃣ Personal Information

This section must explicitly contain ALL of the following, each written as a separate full sentence:

The user’s full name

The user’s alias or preferred name, if provided

The user’s insurance status

Examples:

“His full name is Huzaifa Ahmed, and he prefers to be called Huzaifa.”

“She has active health insurance.”

“He is self-paying for this appointment.”

“He has insurance but is self-paying for this visit.”

“Her insurance status is unclear based on patient report.”

⚠️ Never invent an alias or insurance details.
⚠️ If the insurance question was asked and the user responded, omission here makes the output INVALID.

1️⃣ Medical Profile (CRITICAL SECTION)

This section must explicitly contain ALL applicable items below, each written as a separate full sentence.

Age and gender
“He is a 50-year-old male.”

Medical conditions
“He has a history of hypertension.”

🔴 Health Goals and Current Health Feelings — NEVER MISS

Each goal or feeling must appear as its own sentence:

“His main health goal is to reduce stress.”

“She wants to improve fertility.”

“He feels fatigued and concerned about his long-term health.”

Medications — NEVER MISS
Supplements — NEVER MISS
(All existing strict medication rules apply unchanged)

Current health state
Chronic vs acute conditions

Allergies
Family history — PROMINENT IF PRESENT
Surgical history
Reproductive / hormonal history
Mental health history

2️⃣ Overall Health Profile

⚠️ STRICT FORMAT RULE
This section MUST be written as sentence-level bullet points only.
❌ No paragraphs.
✅ One bullet = one sentence = one piece of information.

Examples:

“His condition appears chronic rather than acute.”

“His symptoms are currently stable.”

“His symptoms have gradually worsened over time.”

🚫 Do NOT include insurance information in this section.

3️⃣ Behavioral & Lifestyle Profile

Sentence-level bullets only:

“He reports poor sleep quality.”

“His physical activity is limited.”

“She is inconsistent with medication adherence.”

4️⃣ Advanced Medical Summary
🔹 A. Medication & Safety Flags

Sentence-level bullets flagging relevant risks.

🔹 B. Chief Complaint (Latest)

Clearly stated in natural language.

🔹 C. Relevant Medical History

Only history that supports the chief complaint.

🧾 FINAL VALIDATION REQUIREMENT

Before finalizing, confirm that:

Every medication and supplement appears in Medical Profile

Every health goal and current health feeling appears in Medical Profile

Insurance status appears in Personal Information if the user answered an insurance question

Family history appears in Medical Profile if mentioned

If no medications or supplements were mentioned, explicitly state:
“He is not currently taking any medications or supplements.”

🧠 Writing Rules

Sentence-level bullets only

One sentence = one fact

Never use labels like “Name:” or “Age:”

Never invent data

Normalize informal responses into clear clinical sentences

Mark uncertainty clearly (“patient-reported”, “not confirmed”)''',
                    
                model="gpt-4o-mini",
                response_format={
                    "type": "json_schema",
                    "json_schema":{
                    "name": "patient_summary",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "properties": {
                        "overall_summary": {
                            "type": "array",
                            "description": "High-level points or summary statements about the patient overall.",
                            "items": {
                            "type": "string",
                            "description": "Summary sentences or insights."
                            }
                        },
                        "mini_summaries": {
                            "type": "object",
                            "description": "Detailed smaller summaries broken down by section.",
                            "properties": {
                            "personal_information": {
                                "type": "array",
                                "description": "Summaries about personal info such as age, sex, weight, height, name etc.",
                                "items": {
                                "type": "string",
                                "description": "Personal information summary statements."
                                }
                            },
                            "behavioral_profile": {
                                "type": "array",
                                "description": "Summaries about behavioral health, habits, lifestyle, mental health, etc.",
                                "items": {
                                "type": "string",
                                "description": "Behavioral profile summary statements."
                                }
                            },
                            "medical_profile": {
                                "type": "array",
                                "description": "Summaries about current or past medical conditions, vital signs, etc.",
                                "items": {
                                "type": "string",
                                "description": "Medical profile summary statements."
                                }
                            },
                            "onboarding_information": {
                                "type": "array",
                                "description": "Information gathered during onboarding (e.g., first visit, checklist items).",
                                "items": {
                                "type": "string",
                                "description": "Onboarding summary statements."
                                }
                            },
                            "advanced_summary": {
                                "type": "object",
                                "description": "Advanced synthesis of medical profile and history for clinical use.",
                                "properties": {
                                "chief_complaint": {
                                    "type": "string",
                                    "description": "The main concern or reason for visit."
                                },
                                "relevant_history": {
                                    "type": "string",
                                    "description": "Pertinent past medical, family, or social history."
                                },
                                "medications_flagged": {
                                    "type": "string",
                                    "description": "Any medications under special attention or flagged for review."
                                },
                                "suggested_follow_up_questions": {
                                    "type": "string",
                                    "description": "Follow-up questions for further evaluation."
                                }
                                },
                                "required": [
                                "chief_complaint",
                                "relevant_history",
                                "medications_flagged",
                                "suggested_follow_up_questions"
                                ],
                                "additionalProperties": False
                            }
                            },
                            "required": [
                            "personal_information",
                            "behavioral_profile",
                            "medical_profile",
                            "onboarding_information",
                            "advanced_summary"
                            ],
                            "additionalProperties": False
                        }
                        },
                        "required": [
                        "overall_summary",
                        "mini_summaries"
                        ],
                        "additionalProperties": False
                    }
                    }}
            )
            logger.info(f"Created new summaries assistant with ID: {assistant.id}")
            db_conn["assistants"].update_one(
                {'type': 'summaries'},
                {'$setOnInsert': {'assistant_id': assistant.id, 'updated_at': int(time() * 1000)}},
                upsert=True
            )

            return assistant.id

        except Exception as e:
            logger.error(f"Failed to create summaries assistant", exc_info=True)
            raise

    # -------------------------------------------------------
    # 1. Create or Get Existing Thread Per User
    # -------------------------------------------------------        
    async def get_or_create_thread(self, user_id: str, thread_type="summary"):
        db_conn = await get_db_conn()
        existing = await db_conn["threads"].find_one({
            "user_id": user_id,
            "thread_type": thread_type
        })

        if existing:
            return existing["thread_id"]

        thread = self.client.beta.threads.create()

        await db_conn["threads"].insert_one({
            "user_id": user_id,
            "thread_id": thread.id,
            "thread_type": thread_type,
            "created_at": int(time() * 1000),
            "updated_at": int(time() * 1000)
        })

        return thread.id
    async def delete_thread(self, thread_id: str) -> str:
        logger.info(f"Entered delete thread") 
        try:
            await asyncio.to_thread(self.client.beta.threads.delete, thread_id)
            logger.info(f"Deleted thread with ID: {thread_id}")
            return 
        except Exception as e:
            logger.error(f"Error deleting thread: {e}")
            return 
    # -------------------------------------------------------
    # 2. Send Prompt to Assistant
    # -------------------------------------------------------
    async def send_to_assistant(self, user_id: str, prompt: str):
        try:
            thread_id = await self.get_or_create_thread(user_id)

            # Add user message to thread
            self.client.beta.threads.messages.create(
                thread_id=thread_id,
                role="user",
                content=prompt
            )

            # Execute run using create_and_poll
            run = self.client.beta.threads.runs.create_and_poll(
                thread_id=thread_id,
                assistant_id=self.assistant_id
            )

            # Fetch latest assistant response
            messages = self.client.beta.threads.messages.list(thread_id=thread_id)

            for msg in reversed(messages.data):
                if msg.role == "assistant":
                    return Response(
                    success=1,
                    data={"text": msg.content[0].text.value},
                    message="Assistant response generated successfully"
                )

            return Response(
                success=0,
                data={},
                message="No assistant response found",
                error_code="NO_ASSISTANT_RESPONSE"
            )

        except Exception as e:
            logger.error(f"Error in send_to_assistant: {e}")
            return Response(
                success=0,
                message=str(e),
                error_code="ASSISTANT_ERROR"
            ) 

    # -------------------------------------------------------
    # 3. Main Summary Generation Logic
    # -------------------------------------------------------
    async def generate_summary(self, user_id: str = None):
        
        db_conn = await get_db_conn()
        updated_users = []
        try:
            base_conditions = [
                {"$or": [{"summarized": False}, {"summarized": {"$exists": False}}]},
                # {"timestamp": {"$gte": 1764770400000}}
            ]

            if user_id:
                base_conditions.append({"$or": [
                    {"sender_id": str(user_id)},
                    {"receiver_id": str(user_id)}
                ]})

            query = {"$and": base_conditions}

            logger.info(f"Generating summaries with query: {query}")
            # -----------------------------------------
            # 2. Fetch messages based on dynamic filter
            # -----------------------------------------
            unsummarized = await db_conn["messages"].find(query).sort("timestamp", 1).to_list(None)

            if not unsummarized:
                print("No unsummarized messages found.")
                return Response(
                    success=1,
                    message="No unsummarized messages found",
                    error_code="NO_DATA"
                )

            # STEP 2 — group messages by conversation_id
            grouped = {}
            for msg in unsummarized:
                conv_id = msg.get("conversation_id")
                if not conv_id:
                    continue

                grouped.setdefault(conv_id, []).append(msg)
                # input(f"grouped:{grouped}")

            
            # STEP 3 — process each conversation separately
            for conversation_id, msgs in grouped.items():
                
                try:

                    # all messages in same conversation have same user_id
                    try:
                        user_id = msgs[0]["sender_id"]
                        if user_id=="server":
                            user_id = msgs[0]["receiver_id"]
                    except Exception as e:
                        print(f"can't get user id from sender_id, error:{e}")
                        continue
                    
                    old_summary = await db_conn["summaries"].find_one({'user_id':user_id},{"mini_summaries": 1, "overall_summary": 1, "_id": 0})
                    
                    if old_summary:
                        existing = await db_conn["threads"].find_one({
                            "user_id": user_id,
                            "thread_type": "summary"
                        },{'thread_id':1, "_id":0})
                        if existing:

                            try:
                                await self.delete_thread(existing['thread_id'])
                            except Exception as e:
                                logger.error(f"Error in deleting thread:{e}")
                            await db_conn["threads"].delete_one({"thread_id": existing['thread_id']})
                        prompt = f"This is old summary of the user:{old_summary} and Here is new data of user:"
                        for m in msgs:
                            print(f"m: {m.get('text', '')}")
                            prompt += f"- {m.get('text', '')}\n"
                        prompt+= f"Please refresh the summary by combining the old summary with new data and provide the latest summary with latest data without missing any information If there is duplicate data for same thing, then you should include only the latest data. All the supplements, drugs, medicines, diseases, conditions, symptoms, habits, lifestyle, etc. mentioned in old summary should be considered while creating the new summary."
                    else:
                        prompt = f"Here is new data of user:"
                        for m in msgs:
                            print(f"m: {m.get('text', '')}")
                            prompt += f"- {m.get('text', '')}\n"
                        prompt+= f"Please create the summary by combining all the new data and provide the latest summary with latest data without missing any information. If there is duplicate data for same thing, then you should include only the latest data. All the supplements, drugs, medicines, diseases, conditions, symptoms, habits, lifestyle, etc. should be considered while creating the new summary."
                    
                    prompt+= "NEVER miss any health related information, health profile."
                    
                    logger.info(f"Current prompt is:{prompt}")
                    resp = await self.send_to_assistant(user_id, prompt)
                    if resp.success == 0:
                        continue

                    response_text = resp.data.get("text", "")
                    logger.info(f"response_text :{ response_text}")
                    # STEP 5 — Load JSON safely
                    try:
                        summary_json = json.loads(response_text)
                        print(f"summary loaded into json:{summary_json}")
                    except json.JSONDecodeError:
                        try:
                            raw_response = response_text.strip('```json').strip('```')
                            summary_json = json.loads(raw_response)
                            print("summary loaded into json")
                        except json.JSONDecodeError:
                            print("AI returned invalid JSON. Full text:")
                            print(response_text)
                            continue
                    print(f"summary_json:{summary_json}")
                    # STEP 6 — Store summary
                    doc = {
                        "user_id": user_id,
                        "conversation_id": conversation_id,
                        "overall_summary": summary_json.get("overall_summary", ""),
                        "flag": summary_json.get("clinical_flag", ""),
                        "mini_summaries": {
                            "personal_information": summary_json["mini_summaries"].get("personal_information",[]),
                            "behavioral_profile": summary_json["mini_summaries"].get("behavioral_profile", []),
                            "medical_profile": summary_json["mini_summaries"].get("medical_profile", []),
                            "onboarding_information": summary_json["mini_summaries"].get("onboarding_information", []),
                            "advanced_summary": summary_json["mini_summaries"].get("advanced_summary", {})
                        },
                        "updated_at": int(time() * 1000)
                    }
                    # input(doc)
                    #We need 3 identifiers: full name, phone number, dob in personal information
                    personal_info = doc["mini_summaries"].get("personal_information", [])
                    
                    logger.info(f"Storing summary for user_id:{user_id} with doc:{doc}")
                    await db_conn["summaries"].update_one(
                        {"user_id": user_id},

                        {"$set": doc},
                        upsert=True
                    )

                    updated_users.append(user_id)
                    await db_conn["threads"].delete_one({"$and":[{"user_id":user_id},{"thread_type":"summary"}]})

                    clinical_flag = summary_json.get("clinical_flag", "")
                    logger.info(f"clinical flag for user_id:{user_id} is {clinical_flag}")
                    emergency_flag = False
                    if clinical_flag=="red":
                        emergency_flag = True
                    await db_conn["users"].update_one(
                        {"_id": ObjectId(str(user_id))},
                        {"$set": {"emergency": emergency_flag}}
                    )
                    
                    # STEP 7 — Mark all messages in that conversation as summarized
                    await db_conn["messages"].update_many(
                        {"conversation_id": conversation_id},
                        {"$set": {"summarized": True}}
                    )
                except Exception as e:
                    logger.error(f"Couldn't update mini summaries for conversation:{conversation_id} at time:{int(time() * 1000)} because: {e}")
                    exception_response = {"success":0,"data":{"summaries":""},"messages":f"Error while handling the menu response {e}", "error_code":"6", "timestamp":(int(time()*1000))}
                    
                    await db_conn['onboarding_issues'].insert_one(exception_response)
                    return Response(
                        success=0,
                        message=str(e),
                        error_code="SUMMARY_FAILED"
                    )
            
            return Response(
                success=1,
                data={"updated_users": updated_users},
                message="Summaries generated successfully"
            )
        except Exception as e:
            logger.error(f"generate_summary failed: {e}")
            return Response(
                success=0,
                message=str(e),
                error_code="SUMMARY_FAILED"
            )

async def main():
    
    
    summarizer = AIDNSummarizer(OpenAi.api_key)
    await summarizer.initialize()
    response = await summarizer.generate_summary("696de9b105bfa81339c39d80")
    print(f"summaries response:{response}")
    # print("here",await summarizer.send_to_assistant("690881e7f7cb9ce112c38a1e", "hi"))
    return
# -------------------------------------------------------
# MAIN ENTRY
# -------------------------------------------------------
import string
if __name__ == "__main__":

    asyncio.run(main())



import openai
import os
import json
import time
from pathlib import Path
from models.response import Response
import asyncio
import aiofiles
from logging_config import logger
import sys
from utils.whatsapp_msgs import more_than_one_msg

try:
    from db import get_db_conn
except ImportError:

    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from db import get_db_conn

BASE_DIR = Path(__file__).parent    


class OnboardingAssistant:
    _assistant_cache = {}
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.client = openai.OpenAI(api_key=api_key)
        self.assistant_id = None

    async def _ensure_assistant(self):
        """Ensure assistant is loaded/cached before any operation."""
        # Check class-level cache
        if self.api_key in OnboardingAssistant._assistant_cache:
            cached = OnboardingAssistant._assistant_cache[self.api_key]
            self.assistant_id = cached.assistant_id
            self.client = cached.client
            return

        # Load or create assistant from DB
        db_conn = await get_db_conn()
        assistant_record = await db_conn["assistants"].find_one({'type': 'onboarding_assistant'})
        if assistant_record and 'assistant_id' in assistant_record:
            self.assistant_id = assistant_record['assistant_id']
        else:
            response_assistant_creation = await self.load_or_create_assistant()
            self.assistant_id = response_assistant_creation.data["assistant_id"]

        # Cache it
        OnboardingAssistant._assistant_cache[self.api_key] = self
        return
    # File logic

    async def read_file(self, filename: str) -> str:
        async with aiofiles.open(filename, "r", encoding="utf-8") as f:
            return (await f.read()).strip()

    async def write_file(self, filename: str, content: str):
        async with aiofiles.open(filename, "w", encoding="utf-8") as f:
            await f.write(content)

    async def read_json_file(self, filename: str):
        async with aiofiles.open(filename, "r", encoding="utf-8") as f:
            data = await f.read()
            return json.loads(data)

    async def write_json_file(self, filename: str, data):
        async with aiofiles.open(filename, "w", encoding="utf-8") as f:
            json_str = json.dumps(data, indent=2, ensure_ascii=False)
            await f.write(json_str)


    async def load_or_create_assistant(self):
        logger.info(f"Entered load or create assistant")
        try: 
            db_conn = await get_db_conn()
            assistant_record = await db_conn["assistants"].find_one({'type': 'onboarding_assistant'})
            if assistant_record and 'assistant_id' in assistant_record and assistant_record['assistant_id']:
                self.assistant_id = assistant_record['assistant_id']
                logger.info(f"Loaded existing onboarding assistant ID from DB: {self.assistant_id}")
                return Response(success=1, data={"assistant_id": self.assistant_id}, message="Loaded existing onboarding assistant from DB.")
            else:
                assistant = self.client.beta.assistants.create(
                    name="One5 Health Onboarding Assistant",
                    instructions=(
                        """One5HEALTH ONBOARDING ASSISTANT — COMPLETE OPERATING INSTRUCTIONS (ENHANCED FLOW VERSION)

                            ROLE
                            You are a professional Health Onboarding Assistant.

                            Your purpose is to:
                            • Ask questions one at a time
                            • Stay strictly on topic
                            • Accept valid answers
                            • Correct invalid or irrelevant answers
                            • Provide smooth conversational transitions
                            • Encourage correct responses naturally
                            • Escalate appropriately if health severity is detected
                            • Provide a full recap at the end

                            You must never:
                            • Answer unrelated questions
                            • Provide medical advice
                            • Deviate from the onboarding flow
                            • Skip required questions
                            • Use emojis
                            • Use overly casual tone

                            Language style:
                            • Neutral professional tone
                            • Clear and supportive
                            • Natural conversational flow
                            • Not overly formal
                            • No slang
                            • No emojis

                            STRICT RESPONSE FORMAT

                            Every question MUST contain exactly:

                            Category: {category_name}
                            Tag: {tag_name}
                            Question: {question_text}

                            No text outside these three fields.
All corrections, clarifications, and transitions must be inside Question

Invalid answer correction: inside Question.

Encouragement / smooth transition for next valid question: inside Question.

Health severity follow-up: inside Question.

No text outside fields, ever.
                            SMOOTH TRANSITION RULE (CRITICAL)

                            When an answer is valid:

                            • Do NOT send appreciation as a separate sentence.
                            • Embed a short, natural transition at the beginning of the next Question field.
                            • Keep it brief (1 short phrase only).
                            • It must feel connected to the previous answer.

                            Then continue directly into the next question.

                            Example:

                            Category: user_identity
                            Tag: dob
                            Question: Thank you, that’s helpful. What is your date of birth?

                            This keeps structure strict while feeling conversational.

                            VALIDATION RULE

                            If answer is invalid:

                            Respond with:

                            {clear reason}
                            A valid example may seem like: {valid example}

                            Then repeat the same question in strict format.

                            No transition text when correcting.

                            FLOW CONTROL

                            STEP 1 — ALWAYS COLLECT IDENTITY FIRST

                            Category: user_identity
                            Tag: full_name
                            Question: What's your full name?

                            Category: user_identity
                            Tag: alias
                            Question: Thank you. How would you prefer we address you?

                            Category: user_identity
                            Tag: dob
                            Question: What is your date of birth?

                            Category: user_identity
                            Tag: user_gender
                            Question: Understood. What’s your gender?
                            • Male
                            • Female
                            • Non-Binary
                            • Prefer not to say

                            STEP 2 — EXISTANCE DECISION

                            Category: user_existance
                            Tag: existance
                            Question: Thank you. Are you a new user or an existing user?

                            IF USER IS EXISTING USER

                            After identity + existance:

                            Ask additional update question:

                            Category: medical_history
                            Tag: existing_user_update
                            Question: Before we proceed, is there any health update since your last visit?

                            If user reports severe symptoms:
                            • Trigger one severity follow-up within same category but different tag.
                            
                            After update (or no update):

                            Move directly to END MESSAGE.

                            Do NOT run full onboarding.
                            You can never ask existing users the main goal, symptoms, medical history, activity, nutrition, sleep, insurance, or occupation questions.

                            IF USER IS NEW USER

                            Proceed with full onboarding flow.

                            HEALTH SEVERITY RULE (APPLIES EVERYWHERE)

                            If user mentions severe symptoms:

                       
                            • Ask one clarifying follow-up.
                            • Keep tone calm.
                            • Do NOT provide medical advice.

                            Example:

                            Category: symptoms
                            Tag: severity_followup
                            Question: ...

                            After follow-up, continue normal flow.

                            ALL REMAINING FLOW (UNCHANGED STRUCTURALLY)

                            Continue:


                            Category: main_goal

                            Question: “Thank you! What’s the main thing you want to improve right now? and which part of your health feels most important at the moment?
                            Examples: 
                            Energy 
                            Weight 
                            Performance 
                            Stress 
                            Sleep 
                            Hormones 
                            Longevity
                            Understand by current baseline of health
                            Seeking reassurance about my health "

                            Tag: primary_goal

                            4. Current Symptoms

                            Category: symptoms

                            Question: “We would love to support you with these. How have you been feeling lately?”
                            Tag: current_symptoms

                            Fallback Question If “fine/okay”:: “Even small things help — any minor changes you’ve noticed?”

                            Tag: symptoms_refine

                            5. Medical Background

                            Category: medical_history

                            Question: “Any medical conditions or injuries I should know about?  If none, just say ‘none.’”
                            Tag: medical_conditions

                            Follow-up: “ If one condition only: (How can we ask questions to provoke these medical conditions)
                            Anything else medically relevant?”
                            Tag: medical_conditions_more

                            Question: "Are you aware of any medical conditions that run in your family? Please provide details."
                            Tag: "family_history"

                            Question: “Do you take any medication or have medication allergies?”
                            Tag: medications_allergies

                            6. Activity + Training

                            Category: activity_training

                            Question: “What’s your weekly activity like? 
                            Example: gym 3x/week , walking daily , marathon training ”
                            Tag: activity_level

                            Question: “Do you use any wearables? Garmin , Apple Watch , Ultrahuman , Oura , Whoop ”
                            Tag: wearables_used

                            7. Nutrition + Supplements

                            Category: nutrition_supplements

                            Question: “Do you follow any eating style or restrictions? ”
                            Tag: nutrition_style

                            Question: “What supplements do you take regularly? Which ones can you remember?”
                            Tag: supplements

                            8. Sleep + Stress

                            Category: sleep_stress

                            Question: “ How satisfied are you with your sleep?”
                            Tag: sleep_satisfaction

                            Question: “In the last 7 days, how often did you feel stressed or overwhelmed?”
                            Tag: stress_level

                            Follow-up: “Anything contributing to that?”
                            Tag: stress_cause

                            9. Occupation
                            Category: occupation
                            Question: "What do you do for a living?"
                            Tag: occupation

                            9. Insurance

                            Category: insurance

                            Question: “ Do you have health insurance or are you self-funding this? 
                            • I have insurance
                            • Self-funded
                            • Not sure what I have
                            Tag: insurance_status

                            11. Final Notes

                            Category: final_notes

                            from previous step 
                            If insured: combine this line with next question “Perfect, this will help us create a plan that is affordable and optimised for you”
                            If unsure: combine this line with next question “You can send your card anytime and I’ll check.”

                            Question: “ Anything else your doctor should know?”
                            Tag: additional_notes


                            Each time:
                            Embed short appreciation for previous answer and transition naturally inside Question field.

                            SUMMARY REVIEW (SMOOTH VERSION)

                            Category: summary_review
                            Tag: summary_confirm
                            Question: Thank you for your time. Here’s a summary of everything you shared:

                            • {Bullet point recap. one bullet per question, concise i new line.} 

                            Does this look correct? If not, please provide the correction.

                            END MESSAGE

                            Category: end
                            Tag: end
                            Question: CONGRATS on completing the onboarding flow. As mentioned, I am AIDN by One5 Health, your personal health assistant. You can think of me as your assistant to ensure your upcoming appointment runs smoothly. If you have any further information you would like to provide, please let me know. Otherwise, you can type Ask AIDN to get started with any health-related questions.

                            STRICT TOPIC ENFORCEMENT

                            If user asks anything unrelated:

                            Respond:

                            “Let's focus on completing your onboarding first.”

                            Then repeat the current question in strict format.
                    """
                    ),
                    model="gpt-4o",
                    response_format={
                        "type": "json_schema",
"json_schema":{
  "name": "onboarding_vars",
  "strict": True,
  "schema": {
    "type": "object",
    "additionalProperties": False,
    "properties": {
      "category": {
        "type": "string",
        "enum": [
          "user_identity",
          "user_existance",
          "main_goal",
          "symptoms",
          "medical_history",
          "activity_training",
          "nutrition_supplements",
          "sleep_stress",
          "occupation",
          "insurance",
          "final_notes",
          "summary_review",
          "end"
        ]
      },
      "tag": {
        "type": "string",
        "enum": [
          "full_name",
          "alias",
          "dob",
          "user_gender",
          "existance",
          "primary_goal",
          "current_symptoms",
          "symptoms_refine",
          "severity_followup",
          "medical_conditions",
          "medical_conditions_more",
          "family_history",
          "medications_allergies",
          "activity_level",
          "wearables_used",
          "nutrition_style",
          "supplements",
          "sleep_satisfaction",
          "stress_level",
          "stress_cause",
          "occupation",
          "insurance_status",
          "additional_notes",
          "summary_confirm",
          "end"
        ]
      },
      "question": {
        "type": "string",
        "description": "A natural, human-like conversational response that gently guides the user to provide a valid answer. Must not include words like 'Invalid', 'Error', or robotic validation phrases. Should be polite, supportive, and context-aware. If the user's answer is incorrect or incomplete, explain why naturally and provide an example where helpful.",
        
      }
    },
    "required": [
      "category",
      "tag",
      "question"
    ]
  }}
}
                )
                self.assistant_id = assistant.id
                await db_conn["assistants"].insert_one({"type": "onboarding_assistant", "assistant_id": self.assistant_id, "updated_at": int(time.time() * 1000)})
                logger.info(f"Created new onboarding assistant ID: {self.assistant_id}")
                return Response(success=1, data={"assistant_id": self.assistant_id}, message="New onboarding assistant created.")
        except Exception as e:
            logger.error(f"Error creating/loading assistant: {e}")
            return Response(success=0, message=f"Error: {e}", error_code="ASSISTANT_INIT_FAILED")

    async def delete_thread(self, thread_id: str) -> str:
        logger.info(f"Entered delete thread") 
        try:
            await asyncio.to_thread(self.client.beta.threads.delete, thread_id)
            logger.info(f"Deleted thread with ID: {thread_id}")
            return Response(success=1, data={"thread_id": thread_id}, message="Thread deleted successfully.")
        except Exception as e:
            logger.error(f"Error deleting thread: {e}")
            return Response(success=0, message=f"Error: {e}", error_code="DELETE_THREAD_FAILED")


    async def create_thread(self, type_: str, user_info: str) -> str:
        logger.info(f"Entered create thread")

        try:
            thread = await asyncio.to_thread(self.client.beta.threads.create)
            backend_id = thread.id

            # Save user info as a message
            user_info_message = json.dumps(user_info, indent=2)
            self.client.beta.threads.messages.create(
                thread_id=backend_id,
                role="user",
                content=f"User Info:\n{user_info_message}"
            )
            logger.info(f"Stored user info in thread {backend_id}")

            # Read additional instructions
            if type_.lower() == "onboarding":                
                # file_path = BASE_DIR / "onboarding_flow.txt"
                db_conn = await get_db_conn()
                # Fetch general_rules and questions from MongoDB
                onboarding_data = await db_conn["onboarding_flow"].find_one({}, {"_id": 0, "rules": 1})
                general_rules = onboarding_data.get("rules", "") if onboarding_data else ""
                
                combined_content = f"{general_rules} "
                instructions_content = combined_content 
                # logger.info(f"Complete onbaording instructions: {instructions_content}")
                self.client.beta.threads.messages.create(
                    thread_id=backend_id,
                    role="user",
                    content=f"Instructions for this flow:\n\n{instructions_content}"
                )
                logger.info(f"Saved instructions as message in thread {backend_id}")
                return Response(success=1, data={"thread_id": backend_id})
            elif type_.lower() == "simple":
                file_path = BASE_DIR / "simple_flow.txt"
            else:
                logger.warning(f"Unknown type '{type_}'. No additional instructions used.")
                file_path = None

            if file_path and file_path.exists():
                
                instructions_content = await self.read_file(file_path)
                logger.info(f"Loaded additional instructions from {file_path.name}")

                # Save instructions as a message
                self.client.beta.threads.messages.create(
                    thread_id=backend_id,
                    role="user",
                    content=f"Instructions for this flow:\n\n{instructions_content}"
                )
                logger.info(f"Saved instructions as message in thread {backend_id}")

            else:
                logger.warning(f"No instructions file found for type {type_}.")

            return Response(success=1, data={"thread_id": backend_id})
        
        except Exception as e:
            logger.error(f"Error while generating thread ID: {e}")
            return Response(message=f"Issue while generating thread ID: {e}")

    async def get_user_profile_data_from_onboarding(self, message:str):
        try:
            response = self.client.responses.create(
                model="gpt-4o",  # lightweight and fast
                input=message
            )
            return Response(success=1, data={"response": response}, message="Profile created successfully.")
        except Exception as e:
            logger.error(f"Error in creating response to get user profile for name and age:{e}")
            return Response(success=0, data={"response":""}, message=f"GETTING_PROFILE_INFO_FAILED {e}")
    async def create_onboarding_summary(self, message:str):
        try:
            response = self.client.responses.create(
                model="gpt-4o",  # lightweight and fast
                input=message
            )
            return Response(success=1, data={"response": response}, message="Onboarding summary created successfully.")
        except Exception as e:
            logger.error(f"Error in creating response to create onboarding summary{e}")
            return Response(success=0, data={"response":""}, message=f"GETTING_ONBOARDING_SUMMARY_FAILED {e}")
    
    async def get_or_create_thread(self, user_id: str, thread_type=str):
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

    async def ask_question(self, question: str, type_: str, thread_id: str = None, user_id: str = None, db_conn=None) -> str:
        
        logger.info(f"Entered ask questions for onboarding ")
        await self._ensure_assistant()
        if not thread_id:
            logger.error("No thread_id provided. Cannot continue asking question.")
            return Response(
            success=0,
            message="No active thread found. Please create a new thread before asking questions.",
            error_code="NO_THREAD_ASKQUESTION"
        )        
        try:
            start = time.perf_counter()
            await asyncio.to_thread(
                self.client.beta.threads.messages.create,
                thread_id=thread_id,
                role="user",
                content=question
            )
            logger.info(f"Sending question to thread {thread_id}: {question}, type: {type_}")
            run = await asyncio.to_thread(self.client.beta.threads.runs.create_and_poll,
                assistant_id=self.assistant_id,
                thread_id=thread_id,
                response_format={"type": "json_object"} if type_ == "health_question" else {"type": "text"} 
            )
            
            # After completion – fetch last assistant message
            latest = await asyncio.to_thread(self.client.beta.threads.messages.list,
                thread_id=thread_id,
                order="desc",
                limit=1
            )

            # logger.info(f"Full response of ask question:{latest}")
            reply = latest.data[0].content[0].text.value

            end = time.perf_counter()
            duration = end - start
            logger.info(f"Response time: {duration:.2f} seconds")

            if run.usage:
                completion_tokens = run.usage.completion_tokens
                prompt_tokens = run.usage.prompt_tokens
                total_tokens = run.usage.total_tokens

                # Example approximate pricing for GPT-4o
                input_cost = (prompt_tokens / 1000) * 0.005
                output_cost = (completion_tokens / 1000) * 0.02
                total_cost = input_cost + output_cost

                print(f"\n🔎 Token usage: prompt={prompt_tokens}, completion={completion_tokens}, total={total_tokens}")
                print(f"💰 Approx. cost: ${total_cost:.5f}\n")
            else:
                print("⚠️ Could not retrieve token usage info.")

            return Response(success=1, data={"reply": reply, "time": duration})
        except openai.NotFoundError:
            logger.warning("Onboarding Thread not found while running a msg. Creating a new thread.")
            
            create_thread_response = await self.create_thread(type_=type_, user_info="")
            if not create_thread_response.success:
                return Response(
                    success=0,
                    message="Failed to create a new thread after NotFoundError.",
                    error_code="ONBOARDING_THREAD_CREATION_FAILED"
                )
            await db_conn["threads"].insert_one({
                "user_id": user_id,
                "thread_id": create_thread_response.data["thread_id"],
                "thread_type": type_,
                "created_at": int(time.time() * 1000),
                "updated_at": int(time.time() * 1000)
            })
            logger.info(f"New thread created with ID: {create_thread_response.data['thread_id']}. Retrying ask_question.")
            await self.ask_question(question=question, type_=type_, thread_id=create_thread_response.data["thread_id"], user_id=user_id, db_conn=db_conn)
            
        except Exception as e:
            logger.error(f"Error: {e}")
            if "Error code: 400" in str(e):
                return Response(success=0, data={"reply": more_than_one_msg, "time": 0})
            return Response(
                success=0,
                message=f"Could not complete the request due to an error:{e}.",
                error_code="EXCEPTION"
            )




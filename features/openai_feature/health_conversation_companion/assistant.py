import os
import json
import sys
from pathlib import Path
from time import time
from datetime import datetime

from db import get_db_conn
try:
    from models.response import Response
    from logging_config import logger
    from features.openai_feature import client
    from .instructions import health_conversation_companion_instruction

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))
    from logging_config import logger
    from models.response import Response
    from features.openai_feature import client
    from instructions import health_conversation_companion_instruction


BASE_DIR = Path(__file__).parent

ASSISTANT_ID_FILE = BASE_DIR / "assistant_id.json"


async def create_or_load_assistant():
    assistant_instructions = f"Given the system instructions, act as a health goal bot for asking patients about their health goals.---{health_conversation_companion_instruction}"

    if os.path.exists(ASSISTANT_ID_FILE):
        with open(ASSISTANT_ID_FILE, "r") as f:
            assistant_id = json.load(f).get("assistant_id")
            if assistant_id:
                logger.info(f"Assistant loaded: {assistant_id}")
                return Response(success=1, data={"assistant_id": assistant_id})
            

        logger.info("Creating new assistant for health related conversation")

        
    else:
        try:
            db_conn = await get_db_conn()
            collection = db_conn["assistants"]

            # 1️⃣ Fetch only what we need (faster)
            assistant_record = await collection.find_one(
                {"type": "health_companion_assistant"},
                {"assistant_id": 1}
            )

            if assistant_record and assistant_record.get("assistant_id"):
                assistant_id = assistant_record["assistant_id"]
                logger.info(f"Loaded assistant from DB: {assistant_id}")

                return Response(
                    success=1,
                    data={"assistant_id": assistant_id},
                    message="Loaded existing assistant from DB."
                )

            # 2️⃣ Create assistant only if not found
            logger.info("No assistant found in DB. Creating new one.")

            assistant = client.beta.assistants.create(
                name="AIDN by One5 Health, a Health Conversation Companion",
                instructions=assistant_instructions,
                model="gpt-4o",
            )

            assistant_id = assistant.id

            # 3️⃣ Atomic upsert (race-safe)
            await db_conn['assistants'].update_one(
                {"type": "health_companion_assistant"},
                {
                    "$set": {
                        "assistant_id": assistant_id,
                        "updated_at": int(time() * 1000)
                    }
                },
                upsert=True
            )

            logger.info(f"Created and stored assistant: {assistant_id}")
            with open(ASSISTANT_ID_FILE, "w") as f:
                json.dump({"assistant_id": assistant.id}, f)
            return Response(
                success=1,
                data={"assistant_id": assistant_id},
                message="New assistant created for health companion conversation."
            )

        except Exception as e:
            logger.error("Error creating/loading assistant", exc_info=True)
            return Response(
                success=0,
                message="Error initializing assistant",
                error_code="ASSISTANT_INIT_FAILED"
            )
        
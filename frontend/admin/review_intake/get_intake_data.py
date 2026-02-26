import math
from pathlib import Path
import sys
import asyncio
from fastapi.responses import JSONResponse
from bson import ObjectId
try:
    from models.response import Response
    from db import get_db_conn
    from logging_config import logger

except ImportError:
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from db import get_db_conn
    from logging_config import logger


file_error_code = "GET_REVIEW_INTAKE"


async def get_user_intake_data_func_worker(user_id: str) -> Response:
    logger.info(f"Fetching full profile data for user_id: {user_id}")

    try:
        db_conn = await get_db_conn()

        # ---------------------------
        # 1. FETCH BASIC USER DETAILS
        # ---------------------------
        user = await db_conn["users"].find_one(
            {"_id": ObjectId(str(user_id))},
            {"_id": 0, "full_name": 1, "age":1, "dob": 1, "updated_at": 1, "profile_score": 1, "on_boarded": 1}
        )

        if not user:
            return Response(message=f"No user found for user_id: {user_id}", error_code='1')

        # ---------------------------
        # 2. FETCH SUMMARIES
        # ---------------------------
        summaries = await db_conn["summaries"].find_one(
            {"user_id": str(user_id)},
            {"_id": 0, "mini_summaries": 1, "overall_summary": 1, "flag": 1}
        )

        # Ensure structure even if collection is empty
        if not summaries:
            logger.info(f"No summaries found for user_id: {user_id}, initializing empty summaries.")
            summaries = {"mini_summaries": [], "overall_summary": "", "flag": "green"}

        # ---------------------------
        # 3. FETCH ONBOARDING DATA
        # ---------------------------
        onboarding = await db_conn["onboarding"].find_one(
            {"user_id": user_id},
            {"_id": 1, "summary": 1, "questions": 1}
        )

        if not onboarding:
            onboarding = {"summary": "", "questions": []}

        if not 'summary' in onboarding:
            onboarding_summary = ""
        else:
            onboarding_summary = onboarding['summary']
        
        if not 'questions' in onboarding:
            onboarding_questions = ''
        else:
            onboarding_questions = onboarding['questions']

        # ---------------------------
        # BUILD FINAL RESPONSE
        # ---------------------------
        data = {
            "user_id": user_id,
            "onboarding_id": str(onboarding["_id"]) if "_id" in onboarding else None,
            "user": user,
            "mini_summaries": summaries,
            "onboarding_summary": onboarding_summary,
            "onboarding_details": onboarding_questions
        }

        logger.info(f"Successfully fetched profile data for user_id: {user_id}: {data}")
        return Response(success=1, data=data)

    except Exception as e:
        logger.error(f"Error while fetching profile data: {e}")
        return Response(
            message="Error while fetching user profile data", error_code='2'
        )



async def get_user_intake_data_func(user_id: str) -> JSONResponse:
    logger.info(f"API call: get_user_profile for user_id: {user_id}")
    try:
        profile_response: Response = await get_user_intake_data_func_worker(user_id)
        status_code = 200 if profile_response.success else 400
        return JSONResponse(content=profile_response.model_dump(), status_code=status_code)

    except Exception as e:
        logger.error(f"Unhandled error in get_user_profile: {e}")
        return JSONResponse(
            content={"success": 0, "message": "Internal server error"},
            status_code=500
        )


# DEBUG RUN
if __name__ == "__main__":
    response = asyncio.run(get_user_profile("6951afe1b6d27d4df2b40d25"))
    print(response.status_code)
    print(response.body)

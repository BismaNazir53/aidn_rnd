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


async def get_user_profile_worker(user_id: str) -> Response:
    logger.info(f"Fetching full profile data for user_id: {user_id}")

    try:
        db_conn = await get_db_conn()

        # ---------------------------
        # 1. FETCH BASIC USER DETAILS
        # ---------------------------
        user = await db_conn["users"].find_one(
            {"_id": ObjectId(str(user_id))},
            {"_id": 0, "full_name": 1, "age": 1, "updated_at": 1}
        )

        if not user:
            return Response(message=f"No user found for user_id: {user_id}", error_code='1')

        # ---------------------------
        # 2. FETCH SUMMARIES
        # ---------------------------
        summaries = await db_conn["summaries"].find_one(
            {"user_id": user_id},
            {"_id": 0, "mini_summaries": 1, "overall_summary": 1}
        )

        # Ensure structure even if collection is empty
        if not summaries:
            summaries = {"mini_summaries": [], "overall_summary": ""}

        # ---------------------------
        # 3. FETCH ONBOARDING DATA
        # ---------------------------
        onboarding = await db_conn["onboarding"].find_one(
            {"user_id": user_id},
            {"_id": 0, "summary": 1, "questions": 1}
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
            "user": user,
            "mini_summaries": summaries,
            "onboarding_summary": onboarding_summary,
            "onboarding_details": onboarding_questions
        }

        logger.info(f"Successfully fetched profile data for user_id: {user_id}")
        return Response(success=1, data=data)

    except Exception as e:
        logger.error(f"Error while fetching profile data: {e}")
        return Response(
            message="Error while fetching user profile data", error_code='2'
        )



async def get_user_profile(user_id: str) -> JSONResponse:
    logger.info(f"API call: get_user_profile for user_id: {user_id}")

    try:
        profile_response: Response = await get_user_profile_worker(user_id)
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
    response = asyncio.run(get_user_profile("690881e7f7cb9ce112c38a1e"))
    print(response.status_code)
    print(response.body)

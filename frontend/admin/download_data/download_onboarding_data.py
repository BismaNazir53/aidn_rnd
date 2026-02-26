import math
from pathlib import Path
import sys
import asyncio
from fastapi.responses import JSONResponse
from bson import ObjectId
import boto3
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


file_error_code = "GET_DAT_FOR_EMAIL"



async def get_user_onboarding_data_for_pdf_worker(onboarding_id: str) -> Response:
    logger.info(f"Fetching profile data for user id: {onboarding_id}")

    try:
        db_conn = await get_db_conn()

        onboarding_docs = await db_conn["onboarding"].find_one(
            {"_id": ObjectId(str(onboarding_id))}, {"questions":0}
        )
        logger.info(f"Onboarding docs: {onboarding_docs}")
        summaries_docs = None
         # ---------------------------
        
        if not onboarding_docs:
            return Response(
                    message="No data exists against this user in onboarding", error_code="4"
                )
        
        if 'user_id' not in onboarding_docs:
            logger.error(f"user_id not found in onboarding document for id: {onboarding_id}")
            return Response(
                message="user_id not found in onboarding document", error_code="3"
            )
        summaries_docs = await db_conn["summaries"].find_one({'user_id': onboarding_docs['user_id']})
            
            
        logger.info(f"Summaries docs: {summaries_docs}")

        onboarding_docs["_id"] = str(onboarding_docs["_id"])
        if summaries_docs:
            summaries_docs["_id"] = str(summaries_docs["_id"])
        
        if not summaries_docs:
            logger.info(f"No summaries found for onboarding_id: {onboarding_id}, initializing empty summaries.")
            summaries_docs = {"mini_summaries": [], "overall_summary": ""}
        # ---------------------------
        # BUILD FINAL RESPONSE
        # ---------------------------
        data = {
            "onboarding_data": onboarding_docs,
            "summaries_data": summaries_docs 
        }


        logger.info(f"Successfully fetched profile data for onboarding: {onboarding_id}")
        return Response(success=1, data=data)

    except Exception as e:
        logger.error(f"Error while fetching profile data: {e}")
        return Response(
            message="Error while fetching user profile data", error_code="2"
        )



async def get_user_onboarding_data_for_pdf(onboarding_id: str) -> JSONResponse:
    logger.info(f"API call: get email data for onboarding_id: {onboarding_id}")

    try:
        profile_response: Response = await get_user_onboarding_data_for_pdf_worker(onboarding_id)
        status_code = 200 if profile_response.success else 400
        return JSONResponse(content=profile_response.model_dump(), status_code=status_code)

    except Exception as e:
        logger.error(f"Unhandled error in get_user_onboarding_data_for_pdf: {e}")
        return JSONResponse(
            content={"success": 0, "message": "Internal server error"},
            status_code=500
        )


# DEBUG RUN
if __name__ == "__main__":
    response = asyncio.run(get_user_onboarding_data_for_pdf("6954f71ca120e6a8ca87edca"))
    print(response.status_code)
    print(response.body)

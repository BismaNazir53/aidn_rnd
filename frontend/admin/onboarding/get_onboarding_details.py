from pathlib import Path
import sys
import asyncio
from fastapi.responses import JSONResponse

try:
    from models.response import Response
    from db import get_db_conn
    from logging_config import logger

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from db import get_db_conn
    from logging_config import logger


file_error_code = "GET_ONBOARDING"


async def get_onboarding_details_function_worker(user_id: str) -> Response:

    logger.info(f"Getting user's onboarding details")

    try:
        db_conn = await get_db_conn()

        onboarding_details = await db_conn["onboarding"].find_one({"user_id": user_id},{"_id": 0})

        if not onboarding_details:
            return Response(message="No onboarding details found for user")
        
        return Response(success=1, data={"onboarding_detail": onboarding_details}, error_code='3')
            
    except Exception as e:
        logger.error(f"Error while getting user's onboarding details")
        return Response(message=f"Error while getting user's onboarding details", error_code='4')


async def get_onboarding_details_function(user_id: str) -> JSONResponse:

    logger.info(f"getting onboarding details")

    try:
        onboarding_response: Response = await get_onboarding_details_function_worker(user_id)
        status_code = 200 if onboarding_response.success else 400
        return JSONResponse(content=onboarding_response.model_dump(), status_code=status_code)

    except Exception as e:
        logger.error(f"Error while working on getting onboarding details: {e}")
        return JSONResponse(content=onboarding_response.model_dump(), status_code=500)


if __name__ == "__main__":
    response = asyncio.run(get_onboarding_details_function("690881e7f7cb9ce112c38a1e"))
    print(response.status_code)
    print(response.body)

import math
from pathlib import Path
import sys
import asyncio
import re
from bson import ObjectId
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


file_error_code = "13"



async def get_user_details_function_worker(user_id: str) -> Response:

    logger.info(f"Working on getting user's details")

    try:
        db_conn = await get_db_conn()

        user_detail = await db_conn["users"].find_one(
                    {"_id": ObjectId(user_id)},
                    {"last_message": 0, "_id": 0}
                )
        
        if not user_detail:
            logger.info(f"No user details found for use_id: {user_id}")
            return Response(message=f"No user details found for use_id: {user_id}")

        logger.info("Returning user details")
        return Response(success=1, data={"user_details": user_detail})
            
    except Exception as e:
        logger.error(f"Error while getting user details: {e}")
        return Response(message=f"Error while getting user details: {e}")


async def get_user_details_function(user_id: str) -> JSONResponse:

    logger.info(f"Getting user details")

    try:
        resp: Response = await get_user_details_function_worker(user_id)
        
        if resp.success:
            logger.info(f"calling workder function")
            return JSONResponse(content=resp.model_dump(), status_code=200)
        
        return JSONResponse(content=resp.model_dump(), status_code=400)

    except Exception as e:
        resp.message = f"Error sending message: {e}"
        resp.error_code = file_error_code + "02"
        logger.error(resp.message)
        return JSONResponse(content=resp, status_code=500)


if __name__ == "__main__":
    response = asyncio.run(get_user_details_function("6878e21b659b602982599efa"))
    print(response.status_code)
    print(response.body)

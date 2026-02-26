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


file_error_code = "GET_REPORTS"


async def get_health_data_function_worker(user_id: str) -> Response:

    logger.info(f"Working on getting user's health data")

    try:
        db_conn = await get_db_conn()

        health_goals = await db_conn["health_data"].find(
            {"user_id": user_id},
            {"_id": 0}
        ).to_list(length=None)

        if not health_goals:
            return Response(message="No health data found for user")
        return Response(success=1, data={"health_data": health_goals})
            
    except Exception as e:
        logger.error(f"Error while getting user's health data")
        return Response(message=f"Error while getting user's health data")


async def get_health_data_function(user_id: str) -> JSONResponse:

    logger.info(f"getting health data")

    try:
        health_data_response: Response = await get_health_data_function_worker(user_id)
        status_code = 200 if health_data_response.success else 400
        return JSONResponse(content=health_data_response.model_dump(), status_code=status_code)

    except Exception as e:
        logger.error(f"Error while getting health data: {e}")
        return JSONResponse(content=health_data_response.model_dump(), status_code=500)


if __name__ == "__main__":
    response = asyncio.run(get_health_data_function("6888c46056625cd43139284f"))
    print(response.status_code)
    print(response.body)

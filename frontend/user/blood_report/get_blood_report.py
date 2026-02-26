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


async def get_blood_report_details_function_worker(user_id: str) -> Response:

    logger.info(f"working on getting user's blood reports")

    try:
        db_conn = await get_db_conn()

        user_blood_reports = await db_conn["blood_tests"].find(
            {"user_id": user_id},
            {"_id": 0, "status": 1, "files": 1, "timestamp": 1, "final_report": 1, "delivered": 1, "delivery_method": 1}
        ).to_list(length=None)

        if not user_blood_reports:
            return Response(message="No blood report found for user")
        return Response(success=1, data={"blood_reports": user_blood_reports})
            
    except Exception as e:
        logger.error(f"Error while getting user's blood reports")
        return Response(message=f"Error while getting user's health reports")


async def get_blood_report_details_function(user_id: str) -> JSONResponse:

    logger.info(f"getting onboarding details")

    try:
        blood_report_response: Response = await get_blood_report_details_function_worker(user_id)
        status_code = 200 if blood_report_response.success else 400
        return JSONResponse(content=blood_report_response.model_dump(), status_code=status_code)

    except Exception as e:
        logger.error(f"Error while working on getting user's blood reports: {e}")
        return JSONResponse(content=blood_report_response.model_dump(), status_code=500)


if __name__ == "__main__":
    response = asyncio.run(get_blood_report_details_function("6878e21b659b602982599efa"))
    print(response.status_code)
    print(response.body)

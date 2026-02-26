import math
from pathlib import Path
import sys
import asyncio
from fastapi.encoders import jsonable_encoder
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


file_error_code = "GET_BUGS"


async def get_all_reports_function_worker(page: int) -> Response:

    logger.info(f"Getting all issues")

    try:
        db_conn = await get_db_conn()
        page_size = 10
        
        bugs = await db_conn["report_bug"].find({}).to_list(length=None)
        total_bugs = len(bugs)
        if total_bugs==0:
            return Response(message=f"No Bugs found.")
        total_pages = int(total_bugs/page_size)+1
        # skip = chunk * page
        skip_count = (page - 1) * page_size
        if skip_count < 0:
            skip_count = 0

        page_bugs = await db_conn["report_bug"].find({},
                    {"_id": 0, "user_id": 1, "mobile_number": 1, "text": 1, "created_at": 1, "status": 1, "created_at_ms": 1},
                ).sort("created_at", -1).skip(skip_count).limit(page_size).to_list(length=None)
        logger.info(f"{len(page_bugs)} Bugs found.")
        return Response(success=1, data={"total_pages" : total_pages, "total_records" :total_bugs, "records_per_page": page_size, "current_page" : page, "Bugs": page_bugs})
            
    except Exception as e:
        logger.error(f"Error while getting Bugs")
        return Response(message=f"Error while getting user's Bugs")


async def get_all_reports_function(page: int) -> JSONResponse:

    logger.info(f"Getting Bugs from DB")

    try:
        bug_response: Response = await get_all_reports_function_worker(page)
        status_code = 200 if bug_response.success else 400
        return JSONResponse(content=jsonable_encoder(bug_response.model_dump()), status_code=status_code)


    except Exception as e:
        logger.error(f"Error while working on getting all Bugs: {e}")
        return JSONResponse(content=jsonable_encoder(bug_response.model_dump()), status_code=500)



if __name__ == "__main__":
    response = asyncio.run(get_all_reports_function(2))
    print(response.status_code)
    print(response.body)

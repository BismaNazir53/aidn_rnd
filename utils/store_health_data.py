import asyncio
import sys
import traceback
from pathlib import Path

try:
    from models.response import Response
    from db import get_db_conn
    from logging_config import logger
    from models.health_data import HealthData
    
except ImportError:

    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from models.health_data import HealthData
    from db import get_db_conn
    from logging_config import logger


async def store_health_data(health_data: HealthData, db_conn):

    try:

        logger.info("storing the health data")
        add_new_health_data = await db_conn["health_data"].insert_one(health_data.model_dump())

        if not add_new_health_data.acknowledged:
            logger.warning(f"Issue while storing health data to DB")
            return Response()

        return Response(success=1)
    except Exception as e:
        tb_str = traceback.format_exc()
        logger.error(f"Error: while storing new health_data: {e}\n{tb_str}")
        return Response(message="Error: while storing new health_data: {e}", error_code="1000")


if __name__ == "__main__":
    temp = HealthData(
        question="what is soraness in throat",
        answer="soarness",
        metric="weight gain",
        source="health_goal"
    )
    db_conn = get_db_conn()

    response = asyncio.run(store_health_data("1231414", temp, db_conn))
    logger.info(response)

# utils/save_report_bug.py
from datetime import datetime, timezone
from pathlib import Path
import sys

try:
    from logging_config import logger
    from models.response import Response

except ImportError:

    project_root = Path().resolve()
    sys.path.append(str(project_root))
    
    from logging_config import logger
    from models.response import Response


async def save_report_bug(mobile_number: str, user_id: str, message_text: str, db_conn) -> Response:
    
    try:
        # 1) Start + log
        logger.info(f"[report_bug] Start: mobile={mobile_number!r}")

        # 3) Build timestamps (UTC)
        now_utc = datetime.now(timezone.utc)
        created_at_ms = int(now_utc.timestamp() * 1000)

        # 4) Prepare the document to insert
        bug_doc = {
            "user_id": user_id,
            "mobile_number": mobile_number,
            "text": message_text,
            "created_at": now_utc,
            "created_at_ms": created_at_ms,
            "status": "Pending"
        }

        # 5) Insert into report_bug
        insert_result = await db_conn["report_bug"].insert_one(bug_doc)
        inserted_id = str(insert_result.inserted_id) if insert_result and insert_result.inserted_id else None
        logger.info(f"[report_bug] Saved. inserted_id={inserted_id}, user_id={user_id}")

        # 6) Build and return Response
        return Response(
            success=1,
            data={
                "inserted_id": inserted_id,
                "user_id": user_id,
                "created_at": now_utc.isoformat(),
                "created_at_ms": created_at_ms
            },
            message="Bug report saved."
        )
        
    except Exception as e:
        # 7) Handle unexpected errors
        logger.error(f"[report_bug] Unexpected error: {e}")
        return Response(message=f"Unexpected error saving bug report: {e}")
    
    
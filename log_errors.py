# error_logger.py

import traceback
import datetime
import sys
import asyncio
from db import get_db_conn

# Import logging from your patched logging config
from logging_config import logging  # monkey patch already applied



# -----------------------------
# Step 2: Async function to log errors
# -----------------------------
async def log_error_to_db(exc: Exception, extra_info: dict = None):
    """
    Logs exception details into MongoDB collection asynchronously.
    """
    db = await get_db_conn()
    error_collection = db.error_logs
    error_doc = {
        "error_type": type(exc).__name__,
        "error_message": str(exc),
        "stack_trace": traceback.format_exc(),
        "timestamp": datetime.datetime.utcnow(),
        "status": "UNRESOLVED",
    }
    if extra_info:
        error_doc.update(extra_info)
    await error_collection.insert_one(error_doc)

# -----------------------------
# Step 3: Async uncaught exception handler
# -----------------------------
def handle_uncaught_exception(exc_type, exc_value, exc_traceback):
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return
    # schedule async logging
    asyncio.get_event_loop().create_task(log_error_to_db(exc_value))
    print(f"Logged uncaught exception: {exc_value}")

sys.excepthook = handle_uncaught_exception

# -----------------------------
# Step 4: Async helper to log manually
# -----------------------------
async def log_manual_error(exc: Exception, extra_info: dict = None):
    """
    Use this function to manually log any exception to MongoDB asynchronously.
    """
    await log_error_to_db(exc, extra_info)

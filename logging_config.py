import logging
import sys
import asyncio
import datetime
import traceback
import threading


# =========================
# Define log format
# =========================
LOG_FORMAT = (
    "%(asctime)s - %(levelname)s - %(name)s - "
    "%(filename)s:%(lineno)d - %(funcName)s - %(message)s"
)

# =========================
# Monkey-patch Logger.error
# =========================
_original_error = logging.Logger.error

def error_with_exc_info(self, msg, *args, **kwargs):
    """
    Automatically attach traceback information
    if an exception is active.
    """
    if "exc_info" not in kwargs:
        kwargs["exc_info"] = True
    return _original_error(self, msg, *args, **kwargs)

logging.Logger.error = error_with_exc_info


# =========================
# MongoDB Logging Handler
# =========================
class MongoDBHandler(logging.Handler):
    def emit(self, record):
        try:
            error_message = record.getMessage()

            if record.exc_info:
                stack_trace = "".join(
                    traceback.format_exception(*record.exc_info)
                )
                error_type = record.exc_info[0].__name__
            else:
                stack_trace = None
                error_type = "UnknownError"

            error_key = f"{error_type}:{error_message}"

            occurrence = {
                "timestamp": datetime.datetime.utcnow(),
                "message": error_message,
                "level": record.levelname,
                "file": record.filename,
                "function": record.funcName,
                "line_number": record.lineno,
            }

            # Async-safe call to save
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

            loop.create_task(
                self.save_to_db(error_key, stack_trace, occurrence)
            )

        except Exception:
            pass  # never break the app because of logging

    async def save_to_db(self, error_key, stack_trace, occurrence):
        # Import inside function to avoid circular import
        from db import get_db_conn
        db = await get_db_conn()
        collection = db.error_logs

        await collection.update_one(
            {"error_key": error_key},
            {
                "$setOnInsert": {
                    "error_key": error_key,
                    "stack_trace": stack_trace,
                    "status": "UNRESOLVED",
                    "first_seen": datetime.datetime.utcnow(),
                },
                "$push": {"occurrences": occurrence},
                "$set": {"last_seen": datetime.datetime.utcnow()},
                "$inc": {"count": 1},
            },
            upsert=True,
        )


# =========================
# Configure root logger
# =========================
mongo_handler = MongoDBHandler()
mongo_handler.setLevel(logging.ERROR)

logging.basicConfig(
    level=logging.INFO,
    format=LOG_FORMAT,
    handlers=[
        logging.StreamHandler(sys.stdout),  # Console handler
        mongo_handler,                     # MongoDB handler
    ]
)

# Get logger
logger = logging.getLogger("One5Health_RnD")


# =========================
# Uncaught exception handlers
# =========================

# 1️⃣ Catch exceptions in main thread
def handle_uncaught_exception(exc_type, exc_value, exc_traceback):
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return
    logger.error(
        "Uncaught exception occurred",
        exc_info=(exc_type, exc_value, exc_traceback),
    )

sys.excepthook = handle_uncaught_exception


# 2️⃣ Catch exceptions in asyncio tasks
def handle_async_exception(loop, context):
    exception = context.get("exception")
    if exception:
        logger.error("Async uncaught exception", exc_info=exception)
    else:
        msg = context.get("message", "Async error without exception")
        logger.error(f"Async uncaught exception: {msg}")

try:
    asyncio.get_event_loop().set_exception_handler(handle_async_exception)
except RuntimeError:
    # If no event loop exists yet
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.set_exception_handler(handle_async_exception)


# 3️⃣ Catch exceptions in threads (Python 3.8+)
def handle_thread_exception(args):
    logger.error(
        "Thread uncaught exception",
        exc_info=(args.exc_type, args.exc_value, args.exc_traceback),
    )

threading.excepthook = handle_thread_exception

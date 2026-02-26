from logging_config import logger
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from config import MongoDB  # your URI/DB_NAME constants


_default_client: AsyncIOMotorClient | None = None
_db_conn: AsyncIOMotorDatabase | None = None


async def get_db_conn() -> AsyncIOMotorDatabase:
    """
    Return a single shared AsyncIOMotorDatabase instance.
    If it's the first call, create it. On later calls, ping it.
    If the ping fails, tear down and recreate the client & db.
    """
    global _default_client, _db_conn

    # First‐time initialization
    if _db_conn is None or _default_client is None:
        logger.info("Initializing new MongoDB client & connection pool")
        _default_client = AsyncIOMotorClient(
            MongoDB.MONGODB_URI
        )
        _db_conn = _default_client[MongoDB.MONGODB_DB_NAME]
        return _db_conn

    # Subsequent calls: check health
    try:
        # The ping command will throw if the server is unreachable
        await _db_conn.command("ping", maxTimeMS=1000)
        logger.info("Connection return from cache")

        return _db_conn

    except Exception as e:
        logger.warning("MongoDB ping failed (%s); recreating client", e)

        # Clean up the old client
        try:
            _default_client.close()
        except Exception:
            logger.exception("Error closing old MongoDB client", exc_info=True)

        logger.info("Connection reinitialization")

        # Reinitialize
        _default_client = AsyncIOMotorClient(
            MongoDB.MONGODB_URI,
            # serverSelectionTimeoutMS=5000,
        )
        _db_conn = _default_client[MongoDB.MONGODB_DB_NAME]
        return _db_conn

from pathlib import Path
import sys

try:
    from models.response import Response
    from logging_config import logger

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from logging_config import logger

async def get_conversation_id(user_id: str, db_conn) -> Response:
    """
    Given the mobile number, return the conversation id of the chat
    """

    response = Response()
    logger.info(f"Getting the conversation id")

    try:
        conversation_response = await db_conn["conversations"].find_one({"user_id": user_id}, {"_id": 1})

        if conversation_response:
            logger.info(f"Successfully get the user's conversation")
            response.data = {"conversation_id": str(conversation_response["_id"])}

            response.success = 1
            return response
        
        logger.info("No conversation found for the user")
        response.data = {"conversation_id": ""}
        response.success = 0
        response.error_code = "01"
        response.message = "No conversation found for the user"
        return response
    
    except Exception as e:
        logger.error(f"Error getting the user's conversation id: {e}")
        response.data = {"conversation_id": ""}
        response.success = 0
        response.error_code = "02"
        response.message = f"Error: No conversation found for the user:{str(e)}"
        return response




if __name__ == "__main__":
    # msg = TwilioMessage(message="Yes", mobile_number="+923067494083")
    # response = asyncio.run(workflow_router(msg))
    # print(response)
    pass

"""
Extract text data from blood report files if exists, using GPT-4o 
"""


from pathlib import Path
import sys
import asyncio

try:
    from models.response import Response
    from logging_config import logger
    from features.openai_feature import client

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from logging_config import logger
    from features.openai_feature import client


async def get_report_text(file_ids: list[dict]) -> Response:

    logger.info(f"Fetching text details from uploaded files")

    upload_content = [
                        {"type": "input_text", 
                         "text": "Return all information including hospital/lab name, test date with each and every text provided in my attached blood reports. Do not miss any information"
                        }
                    ]
    

    for file_id in file_ids:
        upload_content.append(
            {
                "type": "input_file" if file_id["ext"] == ".pdf" else "input_image", 
                "file_id": file_id["id"]
            }
        )

    try:
        # Use the new client.chat.completions.create API
        resp = client.responses.create(
            model="gpt-4o",
            input=[
                {
                    "role": "user",
                    "content": upload_content
                }
            ],
            temperature=0
        )

        chat_response = resp.output[0].content[0].text
        logger.info(chat_response)
        return Response(success=1, data={"assistant_response": chat_response})

    except Exception as e:
        logger.error(f"Error fetching text from files: {e}")
        return Response(message=f"Error fetching text from files: {e}")


if __name__ == "__main__":
    file_ids = [
                    {
                    "id": "file-XTqDW4ZYX79ATy7AWEDuPf",
                    "ext": ".png"
                }
    ]
    response: Response = asyncio.run(get_report_text(file_ids))
    logger.info(response)


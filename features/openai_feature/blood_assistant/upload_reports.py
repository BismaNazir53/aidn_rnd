import asyncio
import io
import os
import sys
from pathlib import Path
import traceback

try:
    from models.response import Response
    from logging_config import logger
    from features.openai_feature import client
    from features.openai_feature.blood_assistant.bloodflow_assistant import get_assistant_id
    from features.openai_feature.blood_assistant.analyze_files import get_report_text

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from logging_config import logger
    from models.response import Response
    from features.openai_feature import client
    from features.openai_feature.blood_assistant.bloodflow_assistant import get_assistant_id
    from features.openai_feature.blood_assistant.analyze_files import get_report_text
  

async def upload_file(thread_id: str, files_bytes: list[dict]):
    """
    Description: Upload files to GPT storage and extract the text from the files and feed to assistant
    thread_id: current user thread
    files_bytes: dict(data: bytes, filename: str)
    """

    try:
        temp_file_ids = []
        for file_bytes in files_bytes:
            # wrap bytes in a file‐like object
            buffer = io.BytesIO(file_bytes["data"])
            filename = file_bytes["filename"]  
            buffer.name = filename  # required so the API sees a filename
            _, file_extension = os.path.splitext(filename)

            file_obj = client.files.create(file=buffer, purpose="assistants")

            if not file_obj:
                logger.error("No valid files uploaded.")
                return Response(message="No valid files uploaded")

            logger.info(f"Uploaded: {file_obj.id}")
            temp_file_ids.append(
                {
                    "id": file_obj.id,
                    "ext": file_extension
                }
            )

        # call text extractor GPT to extract all text from the uploaded files
        get_text_response: Response = await get_report_text(temp_file_ids)

        if not get_text_response.success:
            return get_text_response

        report_text = get_text_response.data["assistant_response"]

        assistant_id_reponse: Response = await get_assistant_id()
        if not assistant_id_reponse.success:
            return Response(message="Assistant ID not found")
        
        assistant_id = assistant_id_reponse.data["assistant_id"]

        prompt = (
            "Here is user's provided report data { "
            f"{report_text}"
            "} analyze it and respond strictly as per the below 3 options with no additional data:\n"
            "If data is a blood report data: Excellent! I can see your [Lab Name] results from [Date] clearly 📋. I found [X] markers to analyze.\n"
            "If content is fuzzy or not understandable: I'm having a bit of trouble reading your results 📋. Could you send a clearer photo Or PDF?\n"
            "If data is irrelevant: This doesn’t look like a blood test. Please upload a lab report with test values like Glucose, Cholesterol, etc."
            "Style rules:\n"
            "Keep it friendly, concise, and clinically neutral.\n"
            "When listing markers in the success line, prefer common names users recognize (e.g., “haemoglobin”, “red blood cells (RBC)”, “platelets”), not internal codes."
        )

        message = client.beta.threads.messages.create(
            thread_id=thread_id,
            role="user",
            content=prompt,
        )

        logger.info(f"Message sent: {message.id}")

        run = client.beta.threads.runs.create(
            thread_id=thread_id,
            assistant_id=assistant_id
        )

        logger.info("Waiting for assistant to process...")
        while run.status not in ["completed", "failed", "cancelled"]:
            await asyncio.sleep(2)
            run = client.beta.threads.runs.retrieve(thread_id=thread_id, run_id=run.id)
            logger.info(f" Status: {run.status}")

        if run.status == "completed":
            # use pagination with desc sorting, to get just the latest message
            messages = client.beta.threads.messages.list(thread_id=thread_id)
            
            logger.info("Assistant reply:")
            for msg in messages.data:
                if msg.role == "assistant":
                    logger.info(f"Assistant response found")

                    assistant_response = msg.content[0].text.value
                    return Response(data={"file_ids": temp_file_ids, "assistant_response": assistant_response}, success=1)
        else:
            logger.info(f"❌ Run failed: {run.status} --- {run.last_error}")
            return Response(message="Run failed:")

        return Response(data={"file_ids": file_obj.id, "assistant_response": "No response found from assistant"}, success=0)
    
    except Exception as e:
        logger.error(f"Error while uploading files to assistant: {e}")
        return Response(message=f"Error while uploading files to assistant: {e}\n{traceback.format_exc()}")


################################## tester ###########################################
async def tester():
    thread_id = "thread_Wxtl0AWm3vKCv6iY6LFjAvL1"
    logger.info(f"thread_id: {thread_id}")
    response = ""
    logger.info(response)


# Example usage
if __name__ == "__main__":
    asyncio.run(tester())
"""
Store onboarding question answer pair, one by one
store/update onboarding summary into onboarding collection
Format onboarding data for user view
"""

from pathlib import Path
import sys
import asyncio
import re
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


async def store_onboarding_question_answer_pair(user_id: str, question: str, answer: str, category: str, label: str, db_conn) -> Response:
    """
    For a given user_id, store the (question, answer) pair in an onboarding document.
    - If no document exists, creates one with questions=[{question, answer}].
    - Otherwise:
      • If that question already exists in the array, overwrite its answer.
      • Else append a new {question, answer} entry.
    """

    response = Response()
    logger.info("Storing onboarding Q&A for user %s", user_id)

    try:
        # 1) Try updating an existing question's answer
        update_result = await db_conn["onboarding"].update_one(
            {"user_id": user_id, "questions.label": label},
            {"$set": {"questions.$.question": question, "questions.$.answer": answer}}
        )

        if update_result.matched_count:
            # We found and updated an existing question
            response.success = 1
            response.message = "Onboarding answer updated"
            response.data = {
                "matched_count": update_result.matched_count,
                "modified_count": update_result.modified_count
            }
            logger.info(response.message)
            return response

        # 2) No existing question entry—push a new one (upsert the document if needed)
        push_result = await db_conn["onboarding"].update_one(
            {"user_id": user_id},
            {"$push": {"questions": {"category": category, "label": label, "question": question, "answer": answer}}},
            upsert=True
        )

        response.success = 1
        response.message = (
            "Onboarding document created with first Q&A"
            if push_result.upserted_id
            else "Onboarding answer appended"
        )
        response.data = {
            "matched_count": push_result.matched_count,
            "upserted_id": str(push_result.upserted_id) if push_result.upserted_id else None
        }
        logger.info(response.message)
        return response

    except Exception as e:
        response.success = 0
        response.message = f"Error storing onboarding answer: {e}"
        response.error_code = "ONB02"
        logger.error(response.message)
        return response
    

async def store_onboarding_question_answers(user_id: str, question_answers: dict, db_conn) -> Response:

    logger.info("Storing onboarding Q&A for user %s", user_id)
    # db_conn = get_db_conn()

    try:
        # 1) Try updating an existing question's answer
        update_result = await db_conn["onboarding"].update_one(
            {"user_id": user_id},
            {"$set": {"questions": question_answers}}
        )

        if update_result.matched_count:
            success_response = Response(success=1)
            # We found and updated an existing question
            success_response.message = "Onboarding answer updated"
            logger.info(success_response.message)
            return success_response


        logger.info("Onboarding not updated")
        return Response(message="Onboarding not updated")

    except Exception as e:
        exception_response = Response(message=f"Error storing onboarding answer: {e}", error_code="ONB02")
        logger.error(exception_response.message)
        return exception_response
    
async def parse_assistant_reply(text: str):

    logger.info(f"Parsing assistant reply: {text}")

    # Extract category and tag anywhere in text
    category_match = re.search(r"Category:\s*(.+)", text)
    tag_match = re.search(r"Tag:\s*(.+)", text)
    question_match = re.search(r"Question:\s*(.+)", text, re.DOTALL)

    category = category_match.group(1).strip() if category_match else None
    tag = tag_match.group(1).strip() if tag_match else None

    # Remove Category and Tag lines from text
    cleaned_text = re.sub(r"Category:\s*.+\n?", "", text)
    cleaned_text = re.sub(r"Tag:\s*.+\n?", "", cleaned_text)

    # Remove Question label
    cleaned_text = re.sub(r"Question:\s*", "", cleaned_text)

    # ✅ Convert literal "\n" into actual newline
    cleaned_text = cleaned_text.replace("\\n", "\n")

    # ✅ Remove anything inside { }
    cleaned_text = re.sub(r"\{.*?\}", "", cleaned_text)

    # ✅ Remove extra blank lines
    cleaned_text = re.sub(r"\n\s*\n+", "\n", cleaned_text)

    cleaned_text = cleaned_text.strip()
    if category and tag:
        return {
            "category": category,
            "tag": tag,
            "question": cleaned_text
        }

    logger.warning("Failed to fully parse reply")
    return {}

async def format_onboarding_questions_answers(question_answers: dict) -> Response:
    
    response = Response()

    try:

        # Build the formatted string
        lines = ["Here is the recap of all your onboarding questions and their answers:"]
        for entry in question_answers:
            q = entry.get("question", "").strip()
            a = entry.get("answer", "").strip()
            lines.append(f"{q}\nAnswer: {a}")

        formatted = "\n\n".join(lines)

        response.success = 1
        response.data = {"qa": formatted}
        response.message = "Onboarding Q&A retrieved"
        return response

    except Exception as e:
        response.success = 0
        response.message = f"Error retrieving onboarding answers: {e}"
        response.error_code = "ONB02"
        logger.error(response.message)
        return response


#################################### file level testing #############################################
async def tester():
    pass


if __name__ == "__main__":
    asyncio.run(tester())
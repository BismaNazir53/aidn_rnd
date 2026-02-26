from pathlib import Path
import sys
import asyncio

try:
    from models.response import Response
    from logging_config import logger
    from models.openai import ValidationResult
    from features.openai_feature import client

except ImportError:
    # for single file run
    # root path of the project
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from logging_config import logger
    from models.openai import ValidationResult
    from features.openai_feature import client


async def validate_user_answer(question: str, answer: str) -> ValidationResult:
    """
    Uses OpenAI function‐calling to validate whether `answer` is an appropriate
    response to `question`. Returns a ValidationResult with a boolean and explanation.
    """

    logger.info(f"validating user's answer")
    response = Response()

    functions = [
        {
            "name": "validate_answer",
            "description": "Validate if the answer correctly addresses the question",
            "parameters": {
                "type": "object",
                "properties": {
                    "is_valid": {
                        "type": "boolean",
                        "description": "True if the answer is correct/relevant, false otherwise"
                    },
                    "explanation": {
                        "type": "string",
                        "description": "A brief explanation of the validation decision"
                    },
                    "selected_answer": {
                        "type": "string",
                        "description": (
                            "If the user replied with a number, then echo a matching option text"
                            "otherwise echo the free-text they provided."
                        )
                    }
                },
                "required": ["is_valid", "explanation", "selected_answer"]
            }
        }
    ]
            # "appropriately addresses the given question."

    messages = [
        {"role": "system", "content": (
            "You are an assistant that analyze user's answer and decide whether it falls within the provided options."
            "user can either choose option number, or can write answer"
        )},
        {"role": "user", "content": f"Question: {question}\nAnswer: {answer}"}
    ]

    try:
        # Use the new client.chat.completions.create API
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            functions=functions,
            function_call={"name": "validate_answer"},
            temperature=0
        )

        choice = resp.choices[0]
        func_call = choice.message.function_call
        if not func_call:
            raise ValueError("Model did not return a function call")

        args_json = func_call.arguments
        result: ValidationResult = ValidationResult.model_validate_json(args_json)

        response.data = {"result": result}
        response.success = 1
        return response

    except Exception as e:
        logger.error(f"Error validating answer with OpenAI: {e}")
        response.success = 0
        response


if __name__ == "__main__":
    QUESTIONS = [
    "Q1: What’s your main health goal right now?\n(Choose one or type your own)\nMore energy\nImprove focus\nGut health\nLose weight\nBetter sleep\nLongevity\nAthletic performance\nOther",
    "Q2: Have you had a blood test done recently?\n(Please select one option)\n1- Yes, I have a PDF or screenshot.\n2- Not yet, I’d like to schedule one.\n3- I’m not sure.",
    "Q3: Any current diagnosed conditions you’re managing?\n(Please select one option)\n1- Pre-diabetes\n2- Hashimoto’s\n3- Anemia\n4- None",
    "Q4: Would you like your health data to be shared with a licensed doctor for further review?\n(Please select one option)\n1- Yes\n2- No\n3- Maybe later"
    ]
    
    q =  QUESTIONS[3]
    a = "3"
    
    response: Response = asyncio.run(validate_user_answer(q,a))
    answer:str = response.data["result"].selected_answer
    print(response.model_dump())
    print(answer.split("- ")[-1].strip())


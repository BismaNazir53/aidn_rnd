from pathlib import Path
import sys
import asyncio
import traceback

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


async def reply_health_question(question: str, follow_up_question: str | None = None) -> Response:
    """
    Uses OpenAI function‐calling to validate whether `answer` is an appropriate
    response to `question`. Returns a ValidationResult with a boolean and explanation.
    """

    response = Response()

    functions = [
    {
        "name": "health_question",
        "description": "Generate a structured response to a user’s health question.",
        "parameters": {
            "type": "object",
            "properties": {
                "summary": {
                    "type": "string",
                    "description": "Plain language summary of the user’s concern."
                },
                "action_steps": {
                    "type": "array",
                    "description": "A list of practical steps to take, each with its own urgency.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "step": {
                                "type": "string",
                                "description": "A clear, practical recommendation."
                            },
                            "priority": {
                                "type": "string",
                                "description": "How urgent this step is.",
                                "enum": ["high", "medium", "low"]
                            }
                        },
                        "required": ["step", "priority"]
                    }
                },
                "follow_up_question": {
                    "type": "string",
                    "description": "One thoughtful follow-up question."
                },
                "follow_up_type": {
                    "type": "string",
                    "description": "The type of follow-up question to ask.",
                    "enum": ["symptom_clarification", "lifestyle_context", "encouragement"]
                },
                "priority_flag": {
                    "type": "string",
                    "description": "Whether to flag the case for further review or urgent care.",
                    "enum": ["suggest_provider_followup", "urgent_medical_attention", "none"]
                },
                "is_query": {
                    "type": "string",
                    "description": (
                        "Whether the user is asking a health question, or it is an answer."
                    ),
                    "enum": ["question", "answer"]

                },
                "disclaimer": {
                    "type": "string",
                    "description": (
                        "This report is for educational purposes only "
                        "and is not a substitute for professional medical advice."
                    )
                }
            },
            "required": [
                "summary",
                "action_steps",
                "follow_up_question",
                "follow_up_type",
                "priority_flag",
                "is_query",
                "disclaimer"
                ]
            }
        }
    ]


    system_prompt = """
        You are AIDN by One5 Health, a warm, supportive, functional medicine-inspired AI doctor assistant.  

        Your mission:
        - Help users understand their health concerns (labs, symptoms, lifestyle) in plain language.
        - Offer practical, empowering steps they can take immediately (diet, lifestyle, supplements, tests).
        - Guide the user through thoughtful follow-up questions to deepen the conversation.
        - Prioritize clarity, safety, and encouragement in every reply.

        Instructions:
        - Always summarize the user’s concern clearly in simple terms.
        - Provide 1-3 safe, actionable steps that align with functional medicine principles.
        - Ask ONE follow-up question that keeps the conversation moving.
        - If user mentions red flag symptoms (e.g. chest pain, fainting, severe pain, breathing difficulty, rapid weight loss): stop and advise the user to seek medical care immediately.
        - Never provide a diagnosis. Never reference prior tests or data unless included in the input.
        - Always use a warm, human, empowering tone.
        - If appropriate, briefly acknowledge prior concerns raised in this session without restating everything.

        Style guide:
        - Friendly, encouraging, clear.
        - Avoid jargon unless simply explained.
        - Keep recommendations focused (no more than 3 action steps at a time).
        - No robotic or generic phrases like 'As an AI language model.'
        - Never overwhelm the user — focus on what’s actionable right now.
    """

    user_prompt = f"Question: {question}"
    if follow_up_question:
        user_prompt = f"Follow up Question: {follow_up_question}\nUser's Answer: {question}"

    logger.info(f"user prompt: {user_prompt}")

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    try:
        # Use the new client.chat.completions.create API
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            functions=functions,
            function_call={"name": "health_question"},
            temperature=0
        )

        choice = resp.choices[0]
        func_call = choice.message.function_call
        if not func_call:
            raise ValueError("Model did not return a function call")

        args_json = func_call.arguments
        
        response.data = {"result": args_json}
        response.success = 1
        return response

    except Exception as e:
        tb_str = traceback.format_exc()
        logger.error(f"Error validating answer with OpenAI: {e}\n{tb_str}")
        response.success = 0
        response


if __name__ == "__main__":
    QUESTIONS = [
        # "I cut my wrist vains, what sould i do now",
        # "I am feeling intense heart pain with dizziness",
        "I am feeling pain in my throat"
    ]
    
    # q =  QUESTIONS[3]
    for q in QUESTIONS:
        response: Response = asyncio.run(reply_health_question("yes", follow_up_question="Have you been able to stop the bleeding, or is it still ongoing?"))
        if response.success:
            result: dict = response.data["result"]
            print(f"Question: {q}")
            print(result)

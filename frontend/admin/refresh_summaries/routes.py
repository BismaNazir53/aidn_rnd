from fastapi import APIRouter, Request, Query
from utils.decorators import verify_jwt_token
from config import OpenAi
from .refresh_mini_summaries import AIDNSummarizer  

router = APIRouter()

@router.get("/{user_id}")
@verify_jwt_token
async def generate_user_summary(request: Request, user_id: str):
    """
    Run the AI summary generator for a specific user.
    """

    summarizer = AIDNSummarizer(OpenAi.api_key)
    await summarizer.initialize()
    result = await summarizer.generate_summary(user_id)
    print(f"result", result)
    return {
        "success": True,
        "message": "Summary generated successfully",
        "data": result
    }

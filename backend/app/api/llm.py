from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.agents.llm_agent import LLMAgent

router = APIRouter(
    prefix="/agents/llm",
    tags=["LLM Agent"]
)


class LLMRequest(BaseModel):
    query: str
    context: str = ""


@router.post("/generate")
def generate_llm_response(request: LLMRequest):
    try:
        agent = LLMAgent()

        response = agent.generate_response(
            query=request.query,
            context=request.context
        )

        return {
            "query": request.query,
            "response": response,
            "model": agent.MODEL_NAME
        }

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:
        error_message = str(e)

        # Gemini may temporarily be unavailable due to
        # model capacity/high demand.
        if "503" in error_message or "UNAVAILABLE" in error_message:
            raise HTTPException(
                status_code=503,
                detail=(
                    "Gemini model is temporarily unavailable due to "
                    "high demand. Please try again later."
                )
            )

        raise HTTPException(
            status_code=500,
            detail=f"LLM generation failed: {error_message}"
        )

from fastapi import APIRouter, HTTPException
from app.schemas.chat import ChatRequest, ChatResponse
from app.agent.agent import run_agent

router = APIRouter(prefix="/api", tags=["AI Chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        reply = await run_agent(request.message)
        return ChatResponse(reply=reply)

    except Exception as error:
        print("AI CHAT ERROR:", repr(error))
        raise HTTPException(
            status_code=502,
            detail="The AI assistant is temporarily unavailable."
        )

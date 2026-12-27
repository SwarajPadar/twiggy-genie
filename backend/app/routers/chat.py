
from fastapi import APIRouter, HTTPException, Depends, Request

from app.schemas.chat import ChatRequest, ChatResponse
from app.agent.agent import run_agent
from app.routers.auth import get_current_user
from app.models import User

router = APIRouter(prefix="/api", tags=["AI Chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    http_request: Request,
    current_user: User = Depends(get_current_user)
):
    try:
        # Extract the authenticated customer's JWT.
        authorization = http_request.headers.get(
            "authorization", ""
        )

        if not authorization.lower().startswith("bearer "):
            raise HTTPException(
                status_code=401,
                detail="Authentication required."
            )

        access_token = authorization.split(" ", 1)[1].strip()

        # Use the trusted database profile, not client-supplied data.
        profile = {
            "customer_name": current_user.customer_name,
            "city": current_user.city,
            "delivery_address": current_user.delivery_address,
            "dietary_preference": current_user.dietary_preference,
            "allergens": current_user.allergens or [],
            "default_budget": current_user.default_budget
        }

        history = [item.model_dump() for item in request.history]

        reply = await run_agent(
    request.message,
    profile,
    access_token,
    history=history
)

        return ChatResponse(reply=reply)

    except HTTPException:
        raise

    except Exception as error:
        print("AI CHAT ERROR:", repr(error))
        raise HTTPException(
            status_code=502,
            detail="The AI assistant is temporarily unavailable."
        )

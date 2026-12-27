from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.agent.agent import process_message
from app.agent.conversation import (
    get_conversation,
    get_conversation_history
)
bearer_scheme = HTTPBearer()

router = APIRouter(
    prefix="/api/genie",
    tags=["Genie Agent"]
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: str | None = None


@router.post("/chat")
async def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
):
    try:
        return await process_message(
            db=db,
            user=current_user,
            message=request.message,
            session_id=request.session_id,
            access_token=credentials.credentials
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )


@router.get("/conversations/{session_id}")
def conversation_history(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conversation = get_conversation(
        db=db,
        user_id=current_user.id,
        session_id=session_id
    )

    return {
        "session_id": conversation.session_id,
        "messages": get_conversation_history(db, conversation)
    }

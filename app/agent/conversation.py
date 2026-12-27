import uuid

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.conversation import Conversation, ConversationMessage


def create_conversation(
    db: Session,
    user_id: int
) -> Conversation:

    conversation = Conversation(
        user_id=user_id,
        session_id=str(uuid.uuid4())
    )

    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    return conversation


def get_conversation(
    db: Session,
    user_id: int,
    session_id: str
) -> Conversation:

    conversation = (
        db.query(Conversation)
        .filter(
            Conversation.session_id == session_id,
            Conversation.user_id == user_id
        )
        .first()
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    return conversation


def save_message(
    db: Session,
    conversation: Conversation,
    role: str,
    content: str
) -> ConversationMessage:

    if role not in {"user", "assistant"}:
        raise ValueError("Invalid conversation message role.")

    message = ConversationMessage(
        conversation_id=conversation.id,
        role=role,
        content=content
    )

    db.add(message)
    db.commit()
    db.refresh(message)

    return message


def get_conversation_history(
    db: Session,
    conversation: Conversation
) -> list[dict]:

    messages = (
        db.query(ConversationMessage)
        .filter(
            ConversationMessage.conversation_id == conversation.id
        )
        .order_by(ConversationMessage.created_at.desc())
        .limit(6)
        .all()
    )

    messages.reverse()

    return [
        {
            "role": message.role,
            "content": message.content[:1500]
        }
        for message in messages
    ]

from mcp.server.auth.provider import AccessToken
from fastapi import HTTPException
from jose import JWTError, jwt

from sqlalchemy.orm import joinedload
from app.core.config import settings
from app.core.database import SessionLocal
from app.models.user import User


def get_user_from_token(authorization: str) -> User:
    """Validate a bearer token and return its active user."""

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid bearer token."
        )

    token = authorization.removeprefix("Bearer ").strip()

    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        user_id = int(payload["sub"])
    except (JWTError, ValueError, KeyError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired authentication token."
        )

    db = SessionLocal()

    try:
        user = (
            db.query(User)
            .options(joinedload(User.profile))
            .filter(
                User.id == user_id,
                User.is_active.is_(True)
            )
            .first()
        )

        if user is None:
            raise HTTPException(
                status_code=401,
                detail="User not found or inactive."
            )

        db.expunge(user)
        return user

    finally:
        db.close()

class JWTTokenVerifier:
    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            payload = jwt.decode(
                token,
                settings.SECRET_KEY,
                algorithms=[settings.ALGORITHM]
            )

            user_id = int(payload["sub"])
            expires_at = int(payload["exp"])

            user = get_user_from_token(f"Bearer {token}")

            return AccessToken(
                token=token,
                client_id=str(user.id),
                scopes=["user"],
                expires_at=expires_at,
                subject=str(user_id)
            )

        except (HTTPException, JWTError, ValueError, KeyError, TypeError):
            return None

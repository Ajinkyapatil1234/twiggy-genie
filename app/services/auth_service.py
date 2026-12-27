from sqlalchemy.orm import Session

from app.models.user import User
from app.models.user_profile import UserProfile
from app.schemas.auth import UserRegister, UserLogin
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token
)


def register_user(db: Session, data: UserRegister):
    existing_user = (
        db.query(User)
        .filter(User.email == data.email)
        .first()
    )

    if existing_user:
        raise ValueError("Email already registered")

    user = User(
        email=str(data.email),
        hashed_password=hash_password(data.password)
    )

    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        full_name=data.full_name,
        address=data.address,
        city=data.city,
        diet=data.diet,
        allergens=data.allergens,
        default_budget=data.default_budget
    )

    db.add(profile)
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": str(user.id)})

    return user, token


def authenticate_user(db: Session, data: UserLogin):
    user = (
        db.query(User)
        .filter(User.email == str(data.email))
        .first()
    )

    if not user or not verify_password(
        data.password,
        user.hashed_password
    ):
        return None

    token = create_access_token({"sub": str(user.id)})

    return user, token

from app.core.dependencies import get_current_user
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.auth import (
    UserRegister,
    UserLogin,
    TokenResponse,
    EvalTokenRequest
)
from app.services.auth_service import (
    register_user,
    authenticate_user
)
from app.models.user import User
from app.models.user_profile import UserProfile
from app.core.security import create_access_token


router = APIRouter(prefix="/api", tags=["Authentication"])


@router.post("/auth/register", response_model=TokenResponse)
def register(
    data: UserRegister,
    db: Session = Depends(get_db)
):
    try:
        _, token = register_user(db, data)
        return {"token": token}
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.post("/auth/login", response_model=TokenResponse)
def login(
    data: UserLogin,
    db: Session = Depends(get_db)
):
    result = authenticate_user(db, data)

    if not result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    _, token = result
    return {"token": token}


@router.post("/eval/token", response_model=TokenResponse)
def create_eval_token(
    data: EvalTokenRequest,
    db: Session = Depends(get_db)
):
    user = User(
        email=f"eval-{__import__('uuid').uuid4().hex}@twiggy.local",
        hashed_password="EVALUATION_ACCOUNT_NO_PASSWORD_LOGIN"
    )

    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        city=data.city,
        diet=data.diet,
        allergens=data.allergens,
        default_budget=data.budget
    )

    db.add(profile)
    db.commit()

    token = create_access_token({"sub": str(user.id)})

    return {"token": token}

@router.get("/auth/me")
def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = db.query(UserProfile).filter(
        UserProfile.user_id == current_user.id
    ).first()

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="User profile not found"
        )

    return {
        "user_id": current_user.id,
        "email": current_user.email,
        "full_name": profile.full_name,
        "diet": profile.diet,
        "allergens": profile.allergens,
        "city": profile.city,
        "budget": float(profile.default_budget)
    }

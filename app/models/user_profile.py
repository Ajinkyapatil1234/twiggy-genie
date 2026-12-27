
from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    JSON,
    Numeric
)
from sqlalchemy.orm import relationship, backref
from app.core.database import Base


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        unique=True,
        nullable=False
    )

    full_name = Column(String(150), nullable=True)

    address = Column(String(500), nullable=True)

    city = Column(String(100), nullable=False)

    diet = Column(
        String(20),
        nullable=False
    )

    allergens = Column(
        JSON,
        default=list,
        nullable=False
    )

    default_budget = Column(
        Numeric(10, 2),
        default=500,
        nullable=False
    )

    user = relationship(
       "User",
       back_populates="profile"
    )

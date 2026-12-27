
from sqlalchemy import (
    Column,
    String,
    Float,
    Boolean,
    Integer
)

from app.core.database import Base


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(
        String(10),
        primary_key=True
    )

    name = Column(
        String(200),
        nullable=False
    )

    city = Column(
        String(100),
        nullable=False,
        index=True
    )

    cuisine = Column(
        String(100),
        nullable=False,
        index=True
    )

    description = Column(
        String(1000),
        nullable=True
    )

    lat = Column(
        Float,
        nullable=False
    )

    lng = Column(
        Float,
        nullable=False
    )

    rating = Column(
        Float,
        nullable=False
    )

    open_hours = Column(
        String(50),
        nullable=False
    )

    is_open = Column(
        Boolean,
        default=True,
        nullable=False,
        index=True
    )

    price_band = Column(
        Integer,
        nullable=False
    )

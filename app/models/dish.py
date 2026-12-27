
from sqlalchemy import (
    Column,
    String,
    Integer,
    Boolean,
    ForeignKey,
    JSON,
    Numeric
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class Dish(Base):
    __tablename__ = "dishes"

    id = Column(
        String(10),
        primary_key=True
    )

    restaurant_id = Column(
        String(10),
        ForeignKey("restaurants.id"),
        nullable=False,
        index=True
    )

    name = Column(
        String(200),
        nullable=False
    )

    veg_type = Column(
        String(20),
        nullable=False,
        index=True
    )

    jain_friendly = Column(
        Boolean,
        default=False,
        nullable=False,
        index=True
    )

    spice_level = Column(
        Integer,
        nullable=False
    )

    allergens = Column(
        JSON,
        default=list,
        nullable=False
    )

    price = Column(
        Numeric(10, 2),
        nullable=False,
        index=True
    )

    prep_minutes = Column(
        Integer,
        nullable=False
    )

    rating = Column(
        Numeric(3, 2),
        nullable=False
    )

    restaurant = relationship("Restaurant", backref="dishes")

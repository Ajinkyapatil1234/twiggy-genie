from sqlalchemy import (
    Column,
    Integer,
    ForeignKey,
    Numeric,
    String
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True, index=True)

    cart_id = Column(
        Integer,
        ForeignKey("carts.id"),
        nullable=False,
        index=True
    )

    dish_id = Column(
        String(10),
        ForeignKey("dishes.id"),
        nullable=False
    )

    quantity = Column(
        Integer,
        default=1,
        nullable=False
    )

    unit_price = Column(
        Numeric(10, 2),
        nullable=False
    )

    cart = relationship("Cart", back_populates="items")

    dish = relationship("Dish")

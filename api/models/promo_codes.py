from sqlalchemy import Boolean, Column, Date, Integer, Numeric, String
from ..dependencies.database import Base


class PromoCode(Base):
    __tablename__ = "promo_codes"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
        autoincrement=True
    )

    code = Column(String(50), unique=True, nullable=False)

    discount_percent = Column(Numeric(5, 2), nullable=False)

    expiration_date = Column(Date, nullable=True)

    is_active = Column(Boolean, nullable=False, default=True)

from sqlalchemy import Column, Integer, Text, Boolean

from app.core.database import Base


class DailyTip(Base):
    __tablename__ = "daily_tips"

    id = Column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    content = Column(Text, nullable=False)

    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )

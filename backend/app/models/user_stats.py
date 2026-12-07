
from sqlalchemy import (
    Column, Integer, SmallInteger, Date,
    ForeignKey
)
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class UserStats(Base):
    __tablename__ = "user_stats"

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True
    )

    total_scans = Column(
        Integer,
        default=0,
        nullable=False
    )

    points = Column(
        Integer,
        default=0,
        nullable=False
    )

    streak_days = Column(
        Integer,
        default=0,
        nullable=False
    )

    last_scan_date = Column(Date, nullable=True)

    level_id = Column(
        SmallInteger,
        ForeignKey("levels.id"),
        nullable=True
    )

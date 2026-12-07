
from sqlalchemy import (
    Column, BigInteger, Boolean, Text,
    DateTime, ForeignKey, SmallInteger, func
)

from app.core.database import Base


class ScanFeedback(Base):
    __tablename__ = "scan_feedback"

    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    scan_id = Column(
        ForeignKey("scans.id", ondelete="CASCADE"),
        nullable=False
    )

    is_correct = Column(Boolean, nullable=False)

    corrected_category_id = Column(
        SmallInteger,
        ForeignKey("waste_categories.id"),
        nullable=True
    )

    note = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

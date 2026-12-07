
from sqlalchemy import (
    Column, BigInteger, SmallInteger,
    Numeric, ForeignKey
)

from app.core.database import Base


class ScanPrediction(Base):
    __tablename__ = "scan_predictions"

    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    scan_id = Column(
        ForeignKey("scans.id", ondelete="CASCADE"),
        nullable=False
    )

    category_id = Column(
        SmallInteger,
        ForeignKey("waste_categories.id"),
        nullable=False
    )

    confidence = Column(
        Numeric(5, 4),
        nullable=False
    )

    rank = Column(SmallInteger, nullable=False)

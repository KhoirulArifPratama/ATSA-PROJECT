
import uuid

from sqlalchemy import (
    Column, String, Integer, Numeric,
    ForeignKey, DateTime, Index, CheckConstraint,
    text, func
)
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class Scan(Base):
    __tablename__ = "scans"

    __table_args__ = (
        CheckConstraint(
            "confidence BETWEEN 0 AND 1",
            name="check_scan_confidence"
        ),
        CheckConstraint(
            "status IN ('success', 'low_confidence', 'error')",
            name="check_scan_status"
        ),
        Index(
            "idx_scans_user_time",
            "user_id",
            "created_at"
        ),
        Index(
            "idx_scans_category",
            "category_id"
        ),
    )

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()")
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    category_id = Column(
        ForeignKey("waste_categories.id"),
        nullable=True
    )

    model_version_id = Column(
        Integer,
        ForeignKey("model_versions.id"),
        nullable=True
    )

    confidence = Column(Numeric(5, 4), nullable=True)

    status = Column(String(20), nullable=False)

    image_url = Column(String, nullable=True)
    thumb_url = Column(String, nullable=True)

    latency_ms = Column(Integer, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

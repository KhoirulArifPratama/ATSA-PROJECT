
from sqlalchemy import (
    Column, Integer, String, Numeric,
    Boolean, DateTime, UniqueConstraint, func
)

from app.core.database import Base


class ModelVersion(Base):
    __tablename__ = "model_versions"

    __table_args__ = (
        UniqueConstraint(
            "name",
            "version",
            name="uq_model_name_version"
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)

    name = Column(String(50), nullable=False)
    version = Column(String(20), nullable=False)
    framework = Column(String(20), nullable=True)

    accuracy = Column(Numeric(5, 4), nullable=True)

    is_active = Column(
        Boolean,
        default=False,
        nullable=False
    )

    deployed_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

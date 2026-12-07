
from sqlalchemy import Column, SmallInteger, String, Integer

from app.core.database import Base


class Level(Base):
    __tablename__ = "levels"

    id = Column(
        SmallInteger,
        primary_key=True,
        autoincrement=True
    )

    name = Column(String(50), nullable=False)

    min_points = Column(
        Integer,
        unique=True,
        nullable=False
    )


from sqlalchemy import Column, SmallInteger, String, Text, Boolean

from app.core.database import Base


class WasteCategory(Base):
    __tablename__ = "waste_categories"

    id = Column(SmallInteger, primary_key=True, autoincrement=True)

    code = Column(String(20), unique=True, nullable=False)
    name = Column(String(50), nullable=False)

    bin_color = Column(String(20), nullable=False)
    bin_type = Column(String(20), nullable=False)

    examples = Column(Text, nullable=True)
    how_to_sort = Column(Text, nullable=True)
    fun_fact = Column(Text, nullable=True)

    color_hex = Column(String(7), nullable=True)

    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )

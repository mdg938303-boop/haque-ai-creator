"""Brand assets (kept in the database) and content category/tags."""
from sqlalchemy import String, LargeBinary, select
from sqlalchemy.orm import Mapped, mapped_column
from .core import *

class Asset(Base):
    __tablename__ = "assets"
    name: Mapped[str] = mapped_column(String(20), primary_key=True)
    data: Mapped[bytes] = mapped_column(LargeBinary)

class Meta(Base):
    __tablename__ = "content_meta"
    content_id: Mapped[int] = mapped_column(primary_key=True)
    category: Mapped[str] = mapped_column(String(50), default="")
    tags: Mapped[str] = mapped_column(String(200), default="")

def brand():
    with DB() as s: found = {a.name: a.data for a in s.scalars(select(Asset))}
    for k in ("intro", "outro"):
        if k in found: found[k] = found[k].decode()
    return found

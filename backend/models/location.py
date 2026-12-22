from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, Float, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from db.database import Base
from models.user import now_utc
class LocationShare(Base):
    __tablename__ = "location_shares"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True)
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    visibility: Mapped[str] = mapped_column(String(16), default="followers")
    precision_m: Mapped[int] = mapped_column(Integer, default=500)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)


class LocationShareViewer(Base):
    __tablename__ = "location_share_viewers"
    __table_args__ = (UniqueConstraint("share_id", "user_id", name="uq_location_share_viewer"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    share_id: Mapped[int] = mapped_column(ForeignKey("location_shares.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)

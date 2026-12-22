from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from db.database import Base


class ChannelPollOption(Base):
    __tablename__ = "channel_poll_options"
    id: Mapped[int] = mapped_column(primary_key=True)
    poll_id: Mapped[int] = mapped_column(ForeignKey("channel_polls.id", ondelete="CASCADE"), index=True)
    label: Mapped[str] = mapped_column(String(80))

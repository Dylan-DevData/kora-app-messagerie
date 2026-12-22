from datetime import datetime
from pydantic import BaseModel, Field
class EventCreate(BaseModel): title: str = Field(min_length=3, max_length=140); description: str = Field(default="", max_length=5000); city: str = Field(default="", max_length=100); venue: str = Field(default="", max_length=200); latitude: float | None = Field(default=None, ge=-90, le=90); longitude: float | None = Field(default=None, ge=-180, le=180); starts_at: datetime; visibility: str = Field(default="public", pattern="^(public|private)$")

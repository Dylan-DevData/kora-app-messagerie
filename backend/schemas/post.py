from datetime import datetime
from pydantic import BaseModel, Field
from schemas.user import UserOut
class PostIn(BaseModel):
    content: str = Field(default="", max_length=2000)
    media_url: str | None = Field(default=None, max_length=500)
class PostOut(BaseModel): id: int; content: str; media_url: str | None = None; created_at: datetime; author: UserOut; likes_count: int; comments_count: int; liked_by_me: bool

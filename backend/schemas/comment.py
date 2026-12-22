from datetime import datetime
from pydantic import BaseModel, Field
from schemas.user import UserOut
class CommentIn(BaseModel): content: str = Field(min_length=1, max_length=1000)
class CommentOut(BaseModel): id: int; content: str; created_at: datetime; user: UserOut

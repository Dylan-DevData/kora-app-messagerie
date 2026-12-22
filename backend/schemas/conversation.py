from pydantic import BaseModel, Field

class ConversationCreate(BaseModel):
    participant_usernames: list[str] = Field(min_length=1, max_length=50)
    kind: str = Field(default="private", pattern="^(private|group)$")

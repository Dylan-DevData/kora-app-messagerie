from pydantic import BaseModel, Field


class EventInvitationIn(BaseModel):
    username: str = Field(min_length=2, max_length=32, pattern="^[a-zA-Z0-9_]+$")

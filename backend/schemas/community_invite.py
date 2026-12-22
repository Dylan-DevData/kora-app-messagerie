from pydantic import BaseModel, Field

class CommunityInviteCreate(BaseModel):
    max_uses: int = Field(default=1, ge=1, le=100)
    expires_in_days: int = Field(default=7, ge=1, le=30)

class CommunityJoinIn(BaseModel):
    invite_token: str | None = Field(default=None, min_length=20, max_length=100)

from pydantic import BaseModel, Field


class ModerationIn(BaseModel):
    action: str = Field(pattern="^(dismiss|remove_post|suspend_user|unsuspend_user)$")
    reason: str = Field(min_length=3, max_length=500)

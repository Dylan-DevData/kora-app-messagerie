from pydantic import BaseModel, Field

class CommunityRoleUpdate(BaseModel):
    role: str = Field(pattern="^(member|moderator|admin)$")

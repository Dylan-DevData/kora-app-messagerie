from pydantic import BaseModel, Field
class ChannelCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str = Field(default="", max_length=500)
    kind: str = Field(default="discussion", pattern="^(discussion|broadcast)$")
    is_private: bool = False

class ChannelUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str = Field(default="", max_length=500)
    kind: str = Field(pattern="^(discussion|broadcast)$")
    is_private: bool | None = None

from pydantic import BaseModel, ConfigDict, EmailStr, Field
class ProfileUpdate(BaseModel):
    display_name: str = Field(min_length=1, max_length=80)
    bio: str = Field(default="", max_length=280)
    avatar_url: str | None = Field(default=None, max_length=500)
class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr | None = None
    username: str
    display_name: str
    bio: str
    avatar_url: str | None
    followers_count: int = 0
    following_count: int = 0
    is_following: bool = False

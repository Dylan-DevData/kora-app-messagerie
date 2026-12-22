from pydantic import BaseModel, Field


class BotCreate(BaseModel):
    username: str = Field(min_length=3, max_length=40, pattern=r"^[a-zA-Z][a-zA-Z0-9_]*$")
    display_name: str = Field(min_length=2, max_length=100)
    description: str = Field(default="", max_length=500)

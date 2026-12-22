from pydantic import BaseModel, Field
class StoryIn(BaseModel):
    content: str = Field(default="", max_length=1000)
    media_url: str | None = Field(default=None, max_length=500)

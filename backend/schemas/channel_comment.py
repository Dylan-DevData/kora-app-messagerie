from pydantic import BaseModel, Field, field_validator


class ChannelCommentIn(BaseModel):
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def trim_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Le commentaire ne peut pas être vide.")
        return value

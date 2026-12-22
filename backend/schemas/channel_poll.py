from pydantic import BaseModel, Field, field_validator


class ChannelPollCreate(BaseModel):
    question: str = Field(min_length=1, max_length=300)
    options: list[str] = Field(min_length=2, max_length=6)
    duration_hours: int | None = Field(default=None, ge=1, le=720)

    @field_validator("options")
    @classmethod
    def clean_options(cls, values: list[str]) -> list[str]:
        cleaned = [item.strip() for item in values]
        if any(not item or len(item) > 80 for item in cleaned):
            raise ValueError("Chaque choix doit contenir de 1 à 80 caractères.")
        if len({item.casefold() for item in cleaned}) != len(cleaned):
            raise ValueError("Les choix doivent être uniques.")
        return cleaned

    @field_validator("question")
    @classmethod
    def clean_question(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("La question ne peut pas être vide.")
        return value


class ChannelPollVoteIn(BaseModel):
    option_id: int = Field(gt=0)

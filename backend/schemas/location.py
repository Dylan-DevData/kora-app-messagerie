from typing import Literal
from pydantic import BaseModel, Field, field_validator


class LocationShareIn(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    visibility: Literal["followers", "selected"] = "followers"
    duration_minutes: int = Field(default=60, ge=5, le=1440)
    precision_m: Literal[100, 500, 1000] = 500
    visible_to: list[str] = Field(default_factory=list, max_length=100)

    @field_validator("visible_to")
    @classmethod
    def normalize_usernames(cls, values: list[str]) -> list[str]:
        cleaned = list(dict.fromkeys(value.strip().lower() for value in values if value.strip()))
        return cleaned

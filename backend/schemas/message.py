from pydantic import BaseModel, Field

class MessageEnvelopeIn(BaseModel):
    payload: str = Field(min_length=1, max_length=100_000)
    payload_kind: str = Field(default="text", pattern="^(text|image|audio|file)$")
    encryption_version: str | None = Field(default=None, max_length=60)

from pydantic import BaseModel, Field

class ImageUploadIn(BaseModel):
    media_type: str = Field(pattern="^(image/png|image/jpeg|image/webp)$")
    content_base64: str = Field(min_length=16, max_length=5_600_000)

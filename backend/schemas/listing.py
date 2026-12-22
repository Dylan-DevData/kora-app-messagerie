from pydantic import BaseModel, Field
class ListingIn(BaseModel): title: str = Field(min_length=3, max_length=140); description: str = Field(default="", max_length=3000); price_xaf: int = Field(gt=0, le=100_000_000); city: str = Field(default="", max_length=100)

from pydantic import BaseModel, Field


class MatrixSessionOut(BaseModel):
    homeserver_url: str
    user_id: str
    device_id: str
    access_token: str


class MatrixProvisionIn(BaseModel):
    password: str = Field(min_length=8, max_length=128)

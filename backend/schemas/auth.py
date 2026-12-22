from pydantic import BaseModel, EmailStr, Field
from schemas.user import UserOut
from schemas.matrix import MatrixSessionOut
class RegisterIn(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=30, pattern=r"^[a-zA-Z0-9_.]+$")
    display_name: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=8, max_length=128)
class LoginIn(BaseModel): email: EmailStr; password: str
class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    matrix_session: MatrixSessionOut | None = None

class RegisterOut(UserOut):
    matrix_status: str = "not_configured"

from pydantic import BaseModel, Field
class AttendanceIn(BaseModel):
    status: str = Field(default="interested", pattern="^(interested|going|not_going)$")

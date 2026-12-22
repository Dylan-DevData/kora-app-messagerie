from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from db.database import get_db
from middleware.auth_middleware import current_user
from models.user import User
from schemas.report import ReportIn
from controllers.report_controller import create_report
router = APIRouter(prefix="/reports", tags=["signalements"])
@router.post("", status_code=201)
def report(data: ReportIn, post_id: int | None = None, username: str | None = None, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return create_report(data, post_id, username, db, viewer)

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from controllers.admin_controller import list_reports, moderate_report
from db.database import get_db
from middleware.auth_middleware import current_user
from models.user import User
from schemas.moderation import ModerationIn

router = APIRouter(prefix="/admin", tags=["modération"])

@router.get("/reports")
def reports(db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return list_reports(db, viewer)

@router.post("/reports/{report_id}/actions")
def action(report_id: int, data: ModerationIn, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return moderate_report(report_id, data, db, viewer)

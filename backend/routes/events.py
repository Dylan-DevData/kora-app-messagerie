from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from controllers.event_controller import create_event, delete_event, invite_to_event, list_events, list_participants, set_attendance
from db.database import get_db
from middleware.auth_middleware import current_user
from models.user import User
from schemas.event import EventCreate
from schemas.event_attendance import AttendanceIn
from schemas.event_invitation import EventInvitationIn

router = APIRouter(prefix="/events", tags=["événements"])

@router.get("")
def index(db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return list_events(db, viewer)

@router.post("", status_code=201)
def create(data: EventCreate, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return create_event(data, db, viewer)

@router.put("/{event_id}/attendance")
def attendance(event_id: int, data: AttendanceIn, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return set_attendance(event_id, data, db, viewer)

@router.post("/{event_id}/invitations", status_code=201)
def invite(event_id: int, data: EventInvitationIn, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return invite_to_event(event_id, data, db, viewer)

@router.get("/{event_id}/participants")
def participants(event_id: int, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return list_participants(event_id, db, viewer)

@router.delete("/{event_id}")
def remove(event_id: int, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return delete_event(event_id, db, viewer)

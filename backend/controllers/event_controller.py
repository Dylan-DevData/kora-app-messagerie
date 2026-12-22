from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from models.event import Event
from models.event_attendance import EventAttendance
from models.event_invitation import EventInvitation
from models.user import User
from schemas.event import EventCreate
from schemas.event_attendance import AttendanceIn
from schemas.event_invitation import EventInvitationIn


def _can_view(event: Event, viewer: User, db: Session) -> bool:
    return event.visibility == "public" or event.organizer_id == viewer.id or bool(db.scalar(
        select(EventInvitation.id).where(EventInvitation.event_id == event.id, EventInvitation.user_id == viewer.id)
    ))


def _out(db: Session, event: Event, viewer: User):
    count = db.scalar(select(func.count()).select_from(EventAttendance).where(EventAttendance.event_id == event.id, EventAttendance.status == "going")) or 0
    invited_count = db.scalar(select(func.count()).select_from(EventInvitation).where(EventInvitation.event_id == event.id)) or 0
    mine = db.scalar(select(EventAttendance.status).where(EventAttendance.event_id == event.id, EventAttendance.user_id == viewer.id))
    organizer = db.get(User, event.organizer_id)
    return {"id": event.id, "title": event.title, "description": event.description, "city": event.city, "venue": event.venue, "latitude": event.latitude, "longitude": event.longitude, "starts_at": event.starts_at, "visibility": event.visibility, "organizer_id": event.organizer_id, "organizer_username": organizer.username if organizer else "", "is_mine": event.organizer_id == viewer.id, "attending_count": count, "invited_count": invited_count, "my_status": mine}


def list_events(db: Session, viewer: User):
    invited = select(EventInvitation.event_id).where(EventInvitation.user_id == viewer.id)
    events = db.scalars(
        select(Event).where(
            Event.starts_at >= datetime.now(timezone.utc),
            or_(Event.visibility == "public", Event.organizer_id == viewer.id, Event.id.in_(invited)),
        ).order_by(Event.starts_at).limit(100)
    ).all()
    return [_out(db, item, viewer) for item in events]


def create_event(data: EventCreate, db: Session, viewer: User):
    if (data.latitude is None) != (data.longitude is None):
        raise HTTPException(422, "Fournissez latitude et longitude ensemble, ou laissez les deux vides.")
    if data.starts_at.tzinfo is None:
        raise HTTPException(422, "La date doit inclure un fuseau horaire.")
    if data.starts_at <= datetime.now(timezone.utc):
        raise HTTPException(422, "La date de l’événement doit être dans le futur.")
    event = Event(organizer_id=viewer.id, title=data.title.strip(), description=data.description.strip(), city=data.city.strip(), venue=data.venue.strip(), latitude=data.latitude, longitude=data.longitude, starts_at=data.starts_at, visibility=data.visibility)
    db.add(event)
    db.commit()
    db.refresh(event)
    return _out(db, event, viewer)


def invite_to_event(event_id: int, data: EventInvitationIn, db: Session, viewer: User):
    event = db.get(Event, event_id)
    if not event:
        raise HTTPException(404, "Événement introuvable.")
    if event.organizer_id != viewer.id:
        raise HTTPException(403, "Seul l’organisateur peut inviter des personnes.")
    target = db.scalar(select(User).where(func.lower(User.username) == data.username.lower()))
    if not target:
        raise HTTPException(404, "Profil introuvable.")
    if target.id == viewer.id:
        raise HTTPException(409, "Vous êtes déjà l’organisateur de cet événement.")
    exists = db.scalar(select(EventInvitation.id).where(EventInvitation.event_id == event.id, EventInvitation.user_id == target.id))
    if not exists:
        db.add(EventInvitation(event_id=event.id, user_id=target.id, invited_by_id=viewer.id))
        db.commit()
    return {"invited": True, "username": target.username}


def list_participants(event_id: int, db: Session, viewer: User):
    event = db.get(Event, event_id)
    if not event or not _can_view(event, viewer, db):
        raise HTTPException(404, "Événement introuvable.")
    rows = db.execute(
        select(EventAttendance, User).join(User, User.id == EventAttendance.user_id)
        .where(EventAttendance.event_id == event_id)
        .order_by(EventAttendance.updated_at)
    ).all()
    return [{"username": user.username, "display_name": user.display_name, "status": attendance.status} for attendance, user in rows]


def delete_event(event_id: int, db: Session, viewer: User):
    event = db.get(Event, event_id)
    if not event:
        raise HTTPException(404, "Événement introuvable.")
    if event.organizer_id != viewer.id:
        raise HTTPException(403, "Seul l’organisateur peut supprimer cet événement.")
    db.delete(event)
    db.commit()
    return {"deleted": True}


def set_attendance(event_id: int, data: AttendanceIn, db: Session, viewer: User):
    event = db.get(Event, event_id)
    if not event or not _can_view(event, viewer, db):
        raise HTTPException(404, "Événement introuvable.")
    row = db.scalar(select(EventAttendance).where(EventAttendance.event_id == event_id, EventAttendance.user_id == viewer.id))
    if data.status == "not_going":
        if row:
            db.delete(row)
            db.commit()
        return {"status": "not_going"}
    if row:
        row.status = data.status
    else:
        db.add(EventAttendance(event_id=event_id, user_id=viewer.id, status=data.status))
    db.commit()
    return {"status": data.status}

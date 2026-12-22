from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from models.notification import Notification
from models.user import User

def notify(db: Session, recipient_id: int, actor_id: int, kind: str, post_id: int | None = None):
    if recipient_id == actor_id:
        return
    db.add(Notification(recipient_id=recipient_id, actor_id=actor_id, kind=kind, post_id=post_id))

def list_notifications(db: Session, viewer: User):
    rows = db.scalars(select(Notification).where(Notification.recipient_id == viewer.id).order_by(Notification.created_at.desc()).limit(100)).all()
    return [{"id": row.id, "kind": row.kind, "post_id": row.post_id, "created_at": row.created_at, "read": row.read_at is not None, "actor": {"username": actor.username, "display_name": actor.display_name, "avatar_url": actor.avatar_url}} for row in rows if (actor := db.get(User, row.actor_id))]

def mark_read(notification_id: int, db: Session, viewer: User):
    row = db.get(Notification, notification_id)
    if not row or row.recipient_id != viewer.id:
        raise HTTPException(404, "Notification introuvable.")
    if row.read_at is None:
        row.read_at = datetime.now(timezone.utc)
        db.commit()
    return {"read": True}

def mark_all_read(db: Session, viewer: User):
    rows = db.scalars(select(Notification).where(Notification.recipient_id == viewer.id, Notification.read_at.is_(None))).all()
    now = datetime.now(timezone.utc)
    for row in rows:
        row.read_at = now
    db.commit()
    return {"updated": len(rows)}

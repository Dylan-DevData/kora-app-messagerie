from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from models.post import Post
from models.report import Report
from models.user import User
from schemas.report import ReportIn

def create_report(data: ReportIn, post_id: int | None, username: str | None, db: Session, viewer: User):
    if bool(post_id) == bool(username): raise HTTPException(422, "Indiquez une publication ou un profil à signaler.")
    target_user = db.scalar(select(User).where(func.lower(User.username) == username.lower())) if username else None
    if post_id and not db.get(Post, post_id): raise HTTPException(404, "Publication introuvable.")
    if username and not target_user: raise HTTPException(404, "Profil introuvable.")
    reason = data.reason.strip()
    if not reason: raise HTTPException(422, "Le motif ne peut pas être vide.")
    db.add(Report(reporter_id=viewer.id, post_id=post_id, reported_user_id=target_user.id if target_user else None, reason=reason)); db.commit()
    return {"reported": True}

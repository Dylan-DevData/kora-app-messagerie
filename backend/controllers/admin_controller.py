from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from models.moderation import ModerationAction
from models.post import Post
from models.report import Report
from models.user import User
from schemas.moderation import ModerationIn


def _admin(viewer: User):
    if not viewer.is_admin:
        raise HTTPException(403, "Accès réservé à la modération.")


def list_reports(db: Session, viewer: User):
    _admin(viewer)
    rows = db.scalars(select(Report).order_by(Report.created_at.desc()).limit(200)).all()
    output = []
    for row in rows:
        reporter = db.get(User, row.reporter_id)
        target = db.get(User, row.reported_user_id) if row.reported_user_id else None
        post = db.get(Post, row.post_id) if row.post_id else None
        output.append({"id": row.id, "reason": row.reason, "created_at": row.created_at, "reporter": reporter.username if reporter else "compte supprimé", "target_username": target.username if target else None, "post_id": row.post_id, "post_excerpt": post.content[:160] if post else None})
    return output


def moderate_report(report_id: int, data: ModerationIn, db: Session, viewer: User):
    _admin(viewer)
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(404, "Signalement introuvable.")
    post_id, user_id = report.post_id, report.reported_user_id
    if data.action == "remove_post":
        if not post_id:
            raise HTTPException(400, "Ce signalement ne concerne pas une publication.")
        post = db.get(Post, post_id)
        if post:
            db.delete(post)
    elif data.action in {"suspend_user", "unsuspend_user"}:
        if not user_id:
            if post_id:
                post = db.get(Post, post_id)
                user_id = post.author_id if post else None
        target = db.get(User, user_id) if user_id else None
        if not target:
            raise HTTPException(400, "Le profil signalé n’est plus disponible.")
        target.is_suspended = data.action == "suspend_user"
    db.add(ModerationAction(admin_id=viewer.id, target_user_id=user_id, target_post_id=post_id, action=data.action, reason=data.reason.strip()))
    db.delete(report)
    db.commit()
    return {"moderated": True, "action": data.action}

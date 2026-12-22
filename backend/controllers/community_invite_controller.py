from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from models.community import Community
from models.community_invite import CommunityInvite
from models.community_member import CommunityMember
from models.user import User
from schemas.community_invite import CommunityInviteCreate

def create_invite(slug: str, data: CommunityInviteCreate, db: Session, viewer: User):
    community = db.scalar(select(Community).where(Community.slug == slug))
    if not community:
        raise HTTPException(404, "Communauté introuvable.")
    role = db.scalar(select(CommunityMember.role).where(CommunityMember.community_id == community.id, CommunityMember.user_id == viewer.id))
    if role not in {"owner", "admin"}:
        raise HTTPException(403, "Seuls les responsables peuvent créer une invitation.")
    token = secrets.token_urlsafe(36)
    row = CommunityInvite(community_id=community.id, created_by_id=viewer.id, token_hash=hashlib.sha256(token.encode()).hexdigest(), max_uses=data.max_uses, expires_at=datetime.now(timezone.utc)+timedelta(days=data.expires_in_days))
    db.add(row); db.commit()
    return {"token": token, "expires_at": row.expires_at, "max_uses": row.max_uses, "warning": "Copiez ce jeton maintenant; il ne sera plus affiche."}

def accept_invite(slug: str, token: str, db: Session, viewer: User):
    community = db.scalar(select(Community).where(Community.slug == slug))
    if not community:
        raise HTTPException(404, "Communauté introuvable.")
    member = db.scalar(select(CommunityMember).where(CommunityMember.community_id == community.id, CommunityMember.user_id == viewer.id))
    if member:
        return {"joined": True}
    digest = hashlib.sha256(token.encode()).hexdigest()
    invite = db.scalar(select(CommunityInvite).where(CommunityInvite.community_id == community.id, CommunityInvite.token_hash == digest).with_for_update())
    expires_at = invite.expires_at.replace(tzinfo=timezone.utc) if invite and invite.expires_at.tzinfo is None else (invite.expires_at if invite else None)
    if not invite or expires_at <= datetime.now(timezone.utc) or invite.use_count >= invite.max_uses:
        raise HTTPException(403, "Invitation invalide ou expirée.")
    invite.use_count += 1
    db.add(CommunityMember(community_id=community.id, user_id=viewer.id))
    db.commit()
    return {"joined": True}

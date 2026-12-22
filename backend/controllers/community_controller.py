import re
from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from controllers.community_invite_controller import accept_invite
from models.community import Community
from models.community_member import CommunityMember
from models.channel import Channel
from models.channel_member import ChannelMember
from models.user import User
from schemas.community import CommunityCreate
from schemas.channel import ChannelCreate, ChannelUpdate
from schemas.community_member import CommunityRoleUpdate
from controllers.channel_controller import add_channel_member, channel_out, list_channel_members, remove_channel_member

def _out(db: Session, community: Community, viewer: User):
    count = db.scalar(select(func.count()).select_from(CommunityMember).where(CommunityMember.community_id == community.id)) or 0
    membership = db.scalar(select(CommunityMember).where(CommunityMember.community_id == community.id, CommunityMember.user_id == viewer.id))
    return {"id": community.id, "slug": community.slug, "name": community.name, "description": community.description, "city": community.city, "is_public": community.is_public, "members_count": count, "role": membership.role if membership else None}

def list_communities(db: Session, viewer: User):
    memberships = select(CommunityMember.community_id).where(CommunityMember.user_id == viewer.id)
    rows = db.scalars(select(Community).where(or_(Community.is_public.is_(True), Community.owner_id == viewer.id, Community.id.in_(memberships))).order_by(Community.created_at.desc()).limit(100)).all()
    return [_out(db, row, viewer) for row in rows]

def get_community(slug: str, db: Session, viewer: User):
    community = db.scalar(select(Community).where(Community.slug == slug))
    if not community: raise HTTPException(404, "Communauté introuvable.")
    membership = db.scalar(select(CommunityMember.id).where(CommunityMember.community_id == community.id, CommunityMember.user_id == viewer.id))
    if not community.is_public and not membership: raise HTTPException(404, "Communauté introuvable.")
    return _out(db, community, viewer)

def create_community(data: CommunityCreate, db: Session, viewer: User):
    stem = re.sub(r"[^a-z0-9]+", "-", data.name.lower()).strip("-")[:38] or "communaute"
    slug, suffix = stem, 2
    while db.scalar(select(Community.id).where(Community.slug == slug)):
        slug = f"{stem[:44]}-{suffix}"; suffix += 1
    community = Community(slug=slug, name=data.name.strip(), description=data.description.strip(), city=data.city.strip(), is_public=data.is_public, owner_id=viewer.id)
    db.add(community); db.flush(); db.add(CommunityMember(community_id=community.id, user_id=viewer.id, role="owner")); db.commit(); db.refresh(community)
    return _out(db, community, viewer)

def join_community(slug: str, db: Session, viewer: User, invite_token: str | None = None):
    community = db.scalar(select(Community).where(Community.slug == slug))
    if not community: raise HTTPException(404, "Communauté introuvable.")
    member = db.scalar(select(CommunityMember).where(CommunityMember.community_id == community.id, CommunityMember.user_id == viewer.id))
    if not community.is_public and not member:
        if not invite_token: raise HTTPException(403, "Un jeton d’invitation est requis.")
        return accept_invite(slug, invite_token, db, viewer)
    if not member: db.add(CommunityMember(community_id=community.id, user_id=viewer.id)); db.commit()
    return {"joined": True}

def leave_community(slug: str, db: Session, viewer: User):
    community = db.scalar(select(Community).where(Community.slug == slug))
    if not community: raise HTTPException(404, "Communauté introuvable.")
    member = db.scalar(select(CommunityMember).where(CommunityMember.community_id == community.id, CommunityMember.user_id == viewer.id))
    if member and member.role == "owner": raise HTTPException(400, "Le propriétaire doit transférer la gestion avant de quitter.")
    if member:
        db.query(ChannelMember).filter(ChannelMember.user_id == viewer.id, ChannelMember.channel_id.in_(select(Channel.id).where(Channel.community_id == community.id))).delete(synchronize_session=False)
        db.delete(member); db.commit()
    return {"joined": False}

def list_channels(slug: str, db: Session, viewer: User):
    community = db.scalar(select(Community).where(Community.slug == slug))
    if not community: raise HTTPException(404, "Communauté introuvable.")
    member = db.scalar(select(CommunityMember).where(CommunityMember.community_id == community.id, CommunityMember.user_id == viewer.id))
    if not community.is_public and not member: raise HTTPException(404, "Communauté introuvable.")
    return [channel_out(db, c, viewer) for c in db.scalars(select(Channel).where(Channel.community_id == community.id).order_by(Channel.id)) if not c.is_private or (member and member.role in {"owner", "admin", "moderator"}) or (member and db.scalar(select(ChannelMember.id).where(ChannelMember.channel_id == c.id, ChannelMember.user_id == viewer.id)))]

def create_channel(slug: str, data: ChannelCreate, db: Session, viewer: User):
    community = db.scalar(select(Community).where(Community.slug == slug))
    if not community: raise HTTPException(404, "Communauté introuvable.")
    member = db.scalar(select(CommunityMember).where(CommunityMember.community_id == community.id, CommunityMember.user_id == viewer.id))
    if not member or member.role not in ("owner", "admin", "moderator"): raise HTTPException(403, "Seuls les responsables peuvent créer un canal.")
    row = Channel(community_id=community.id, name=data.name.strip(), description=data.description.strip(), kind=data.kind, is_private=data.is_private)
    db.add(row); db.flush()
    if row.is_private:
        db.add(ChannelMember(channel_id=row.id, user_id=viewer.id, added_by_id=viewer.id))
    db.commit(); db.refresh(row)
    return channel_out(db, row, viewer)

def update_channel(slug: str, channel_id: int, data: ChannelUpdate, db: Session, viewer: User):
    community = db.scalar(select(Community).where(Community.slug == slug))
    if not community: raise HTTPException(404, "Communauté introuvable.")
    membership = db.scalar(select(CommunityMember).where(CommunityMember.community_id == community.id, CommunityMember.user_id == viewer.id))
    if not membership or membership.role not in {"owner", "admin"}: raise HTTPException(403, "Seuls le propriétaire et les administrateurs peuvent modifier un canal.")
    channel = db.scalar(select(Channel).where(Channel.id == channel_id, Channel.community_id == community.id))
    if not channel: raise HTTPException(404, "Canal introuvable.")
    channel.name = data.name.strip(); channel.description = data.description.strip(); channel.kind = data.kind
    if data.is_private is not None: channel.is_private = data.is_private
    db.commit(); db.refresh(channel)
    return channel_out(db, channel, viewer)

def delete_channel(slug: str, channel_id: int, db: Session, viewer: User):
    community = db.scalar(select(Community).where(Community.slug == slug))
    if not community: raise HTTPException(404, "Communauté introuvable.")
    membership = db.scalar(select(CommunityMember).where(CommunityMember.community_id == community.id, CommunityMember.user_id == viewer.id))
    if not membership or membership.role not in {"owner", "admin"}: raise HTTPException(403, "Seuls le propriétaire et les administrateurs peuvent supprimer un canal.")
    channel = db.scalar(select(Channel).where(Channel.id == channel_id, Channel.community_id == community.id))
    if not channel: raise HTTPException(404, "Canal introuvable.")
    db.delete(channel); db.commit()
    return {"deleted": True}

def list_members(slug: str, db: Session, viewer: User):
    community = db.scalar(select(Community).where(Community.slug == slug))
    if not community: raise HTTPException(404, "Communauté introuvable.")
    membership = db.scalar(select(CommunityMember).where(CommunityMember.community_id == community.id, CommunityMember.user_id == viewer.id))
    if not community.is_public and not membership: raise HTTPException(404, "Communauté introuvable.")
    rows = db.scalars(select(CommunityMember).where(CommunityMember.community_id == community.id).order_by(CommunityMember.joined_at)).all()
    return [{"username": person.username, "display_name": person.display_name, "avatar_url": person.avatar_url, "role": row.role, "joined_at": row.joined_at} for row in rows if (person := db.get(User, row.user_id))]

def update_member_role(slug: str, username: str, data: CommunityRoleUpdate, db: Session, viewer: User):
    community = db.scalar(select(Community).where(Community.slug == slug))
    if not community: raise HTTPException(404, "Communauté introuvable.")
    actor = db.scalar(select(CommunityMember).where(CommunityMember.community_id == community.id, CommunityMember.user_id == viewer.id))
    if not actor or actor.role not in {"owner", "admin"}: raise HTTPException(403, "Action réservée aux responsables.")
    target_user = db.scalar(select(User).where(func.lower(User.username) == username.lower()))
    target = db.scalar(select(CommunityMember).where(CommunityMember.community_id == community.id, CommunityMember.user_id == target_user.id)) if target_user else None
    if not target: raise HTTPException(404, "Membre introuvable.")
    if target.role == "owner": raise HTTPException(403, "Le rôle du propriétaire ne peut pas être modifié ici.")
    if actor.role != "owner" and (target.role == "admin" or data.role == "admin"):
        raise HTTPException(403, "Seul le propriétaire peut gérer les administrateurs.")
    target.role = data.role; db.commit()
    return {"username": target_user.username, "role": target.role}

def remove_member(slug: str, username: str, db: Session, viewer: User):
    community = db.scalar(select(Community).where(Community.slug == slug))
    if not community: raise HTTPException(404, "Communauté introuvable.")
    actor = db.scalar(select(CommunityMember).where(CommunityMember.community_id == community.id, CommunityMember.user_id == viewer.id))
    target_user = db.scalar(select(User).where(func.lower(User.username) == username.lower()))
    target = db.scalar(select(CommunityMember).where(CommunityMember.community_id == community.id, CommunityMember.user_id == target_user.id)) if target_user else None
    if not actor or actor.role not in {"owner", "admin", "moderator"}: raise HTTPException(403, "Action réservée à la modération.")
    if not target: raise HTTPException(404, "Membre introuvable.")
    if target.role == "owner" or target.user_id == viewer.id: raise HTTPException(403, "Le propriétaire et vous-même ne pouvez pas être retirés par cette action.")
    if actor.role == "moderator" and target.role != "member": raise HTTPException(403, "Un modérateur peut retirer uniquement un membre.")
    if actor.role == "admin" and target.role in {"owner", "admin"}: raise HTTPException(403, "Un administrateur ne peut pas retirer un autre responsable.")
    db.query(ChannelMember).filter(ChannelMember.user_id == target.user_id, ChannelMember.channel_id.in_(select(Channel.id).where(Channel.community_id == community.id))).delete(synchronize_session=False)
    db.delete(target); db.commit()
    return {"removed": True}

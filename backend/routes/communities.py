from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from controllers.community_controller import add_channel_member, create_channel, create_community, delete_channel, get_community, join_community, leave_community, list_channel_members, list_channels, list_communities, list_members, remove_channel_member, remove_member, update_channel, update_member_role
from controllers.community_invite_controller import create_invite
from db.database import get_db
from middleware.auth_middleware import current_user
from models.user import User
from schemas.community import CommunityCreate
from schemas.channel import ChannelCreate, ChannelUpdate
from schemas.community_invite import CommunityInviteCreate, CommunityJoinIn
from schemas.community_member import CommunityRoleUpdate

router = APIRouter(prefix="/communities", tags=["communautés"])

@router.get("")
def index(db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return list_communities(db, viewer)

@router.post("", status_code=201)
def create(data: CommunityCreate, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return create_community(data, db, viewer)

@router.get("/{slug}")
def show(slug: str, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return get_community(slug, db, viewer)

@router.put("/{slug}/membership")
def join(slug: str, data: CommunityJoinIn | None = None, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return join_community(slug, db, viewer, data.invite_token if data else None)

@router.delete("/{slug}/membership")
def leave(slug: str, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return leave_community(slug, db, viewer)

@router.get("/{slug}/channels")
def channels(slug: str, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return list_channels(slug, db, viewer)

@router.post("/{slug}/channels", status_code=201)
def add_channel(slug: str, data: ChannelCreate, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return create_channel(slug, data, db, viewer)

@router.patch("/{slug}/channels/{channel_id}")
def edit_channel(slug: str, channel_id: int, data: ChannelUpdate, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return update_channel(slug, channel_id, data, db, viewer)

@router.delete("/{slug}/channels/{channel_id}")
def remove_channel(slug: str, channel_id: int, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return delete_channel(slug, channel_id, db, viewer)

@router.get("/{slug}/channels/{channel_id}/members")
def channel_members(slug: str, channel_id: int, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return list_channel_members(slug, channel_id, db, viewer)

@router.put("/{slug}/channels/{channel_id}/members/{username}")
def add_channel_user(slug: str, channel_id: int, username: str, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return add_channel_member(slug, channel_id, username, db, viewer)

@router.delete("/{slug}/channels/{channel_id}/members/{username}")
def remove_channel_user(slug: str, channel_id: int, username: str, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return remove_channel_member(slug, channel_id, username, db, viewer)

@router.post("/{slug}/invites", status_code=201)
def invite(slug: str, data: CommunityInviteCreate, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return create_invite(slug, data, db, viewer)

@router.get("/{slug}/members")
def members(slug: str, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return list_members(slug, db, viewer)

@router.patch("/{slug}/members/{username}")
def role(slug: str, username: str, data: CommunityRoleUpdate, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return update_member_role(slug, username, data, db, viewer)

@router.delete("/{slug}/members/{username}")
def kick(slug: str, username: str, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return remove_member(slug, username, db, viewer)

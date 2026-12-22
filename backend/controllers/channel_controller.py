from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from models.channel import Channel
from models.channel_member import ChannelMember
from models.channel_comment import ChannelComment
from models.channel_post import ChannelPost
from models.community import Community
from models.community_member import CommunityMember
from models.user import User
from schemas.channel_post import ChannelPostIn
from models.channel_poll import ChannelPoll
from models.channel_poll_option import ChannelPollOption
from models.channel_poll_vote import ChannelPollVote
from schemas.channel_poll import ChannelPollCreate, ChannelPollVoteIn
from schemas.channel_comment import ChannelCommentIn

def _context(slug: str, channel_id: int, db: Session, viewer: User):
    community = db.scalar(select(Community).where(Community.slug == slug))
    channel = db.get(Channel, channel_id)
    if not community or not channel or channel.community_id != community.id:
        raise HTTPException(404, "Canal introuvable.")
    membership = db.scalar(select(CommunityMember).where(CommunityMember.community_id == community.id, CommunityMember.user_id == viewer.id))
    if not community.is_public and not membership:
        raise HTTPException(403, "Rejoignez cette communauté pour accéder au canal.")
    if channel.is_private and not membership:
        raise HTTPException(404, "Canal introuvable.")
    if channel.is_private and membership.role not in {"owner", "admin", "moderator"}:
        channel_membership = db.scalar(select(ChannelMember.id).where(ChannelMember.channel_id == channel.id, ChannelMember.user_id == viewer.id))
        if not channel_membership:
            raise HTTPException(404, "Canal introuvable.")
    return community, channel, membership


def channel_out(db: Session, channel: Channel, viewer: User):
    community = db.get(Community, channel.community_id)
    if channel.is_private:
        members_count = db.scalar(select(func.count()).select_from(ChannelMember).where(ChannelMember.channel_id == channel.id)) or 0
    else:
        members_count = db.scalar(select(func.count()).select_from(CommunityMember).where(CommunityMember.community_id == channel.community_id)) or 0
    posts_count = db.scalar(select(func.count()).select_from(ChannelPost).where(ChannelPost.channel_id == channel.id)) or 0
    membership = db.scalar(select(CommunityMember).where(CommunityMember.community_id == channel.community_id, CommunityMember.user_id == viewer.id))
    is_member = bool(membership and membership.role in {"owner", "admin", "moderator"}) or bool(db.scalar(select(ChannelMember.id).where(ChannelMember.channel_id == channel.id, ChannelMember.user_id == viewer.id)))
    can_access = (community.is_public or membership is not None) and (not channel.is_private or is_member)
    return {"id": channel.id, "name": channel.name, "description": channel.description, "kind": channel.kind, "is_private": channel.is_private, "members_count": members_count, "posts_count": posts_count, "can_access": can_access}

def list_channel_posts(slug: str, channel_id: int, db: Session, viewer: User):
    _context(slug, channel_id, db, viewer)
    rows = db.scalars(select(ChannelPost).where(ChannelPost.channel_id == channel_id).order_by(ChannelPost.created_at.desc()).limit(100)).all()
    return [{"id": row.id, "content": row.content, "created_at": row.created_at, "author": db.get(User, row.author_id).username, "comments_count": db.scalar(select(func.count()).select_from(ChannelComment).where(ChannelComment.post_id == row.id)) or 0, "poll": _poll_out(db, poll, viewer.id) if (poll := db.scalar(select(ChannelPoll).where(ChannelPoll.post_id == row.id))) else None} for row in rows]

def create_channel_post(slug: str, channel_id: int, data: ChannelPostIn, db: Session, viewer: User):
    community, channel, membership = _context(slug, channel_id, db, viewer)
    if not membership:
        raise HTTPException(403, "Rejoignez la communauté avant de publier.")
    content = data.content.strip()
    if channel.kind == "broadcast" and membership.role not in {"owner", "admin", "moderator"}:
        raise HTTPException(403, "Seuls les responsables peuvent publier dans ce canal d?annonces.")
    if not content:
        raise HTTPException(422, "La publication ne peut pas être vide.")
    row = ChannelPost(channel_id=channel.id, author_id=viewer.id, content=content)
    db.add(row); db.commit(); db.refresh(row)
    return {"id": row.id, "content": row.content, "created_at": row.created_at, "author": viewer.username, "comments_count": 0, "poll": None}


def delete_channel_post(slug: str, channel_id: int, post_id: int, db: Session, viewer: User):
    _, channel, membership = _context(slug, channel_id, db, viewer)
    post = db.scalar(select(ChannelPost).where(ChannelPost.id == post_id, ChannelPost.channel_id == channel.id))
    if not post:
        raise HTTPException(404, "Publication introuvable.")
    if post.author_id != viewer.id and (not membership or membership.role not in {"owner", "admin", "moderator"}):
        raise HTTPException(403, "Seuls l'auteur et les responsables peuvent supprimer cette publication.")
    db.delete(post); db.commit()
    return {"deleted": True}


def _poll_out(db: Session, poll: ChannelPoll, user_id: int):
    options = db.scalars(select(ChannelPollOption).where(ChannelPollOption.poll_id == poll.id).order_by(ChannelPollOption.id)).all()
    vote_counts = dict(db.execute(select(ChannelPollVote.option_id, func.count()).where(ChannelPollVote.poll_id == poll.id).group_by(ChannelPollVote.option_id)).all())
    own_vote = db.scalar(select(ChannelPollVote).where(ChannelPollVote.poll_id == poll.id, ChannelPollVote.user_id == user_id))
    closes_at = poll.closes_at
    if closes_at and closes_at.tzinfo is None:
        closes_at = closes_at.replace(tzinfo=timezone.utc)
    total = sum(vote_counts.values())
    return {"id": poll.id, "question": poll.question, "closes_at": poll.closes_at, "closed": bool(closes_at and closes_at <= datetime.now(timezone.utc)), "total_votes": total, "my_option_id": own_vote.option_id if own_vote else None, "options": [{"id": option.id, "label": option.label, "votes": vote_counts.get(option.id, 0)} for option in options]}


def create_channel_poll(slug: str, channel_id: int, data: ChannelPollCreate, db: Session, viewer: User):
    community, channel, membership = _context(slug, channel_id, db, viewer)
    if not membership:
        raise HTTPException(403, "Rejoignez la communauté avant de publier un sondage.")
    if channel.kind == "broadcast" and membership.role not in {"owner", "admin", "moderator"}:
        raise HTTPException(403, "Seuls les responsables peuvent publier dans ce canal d'annonces.")
    post = ChannelPost(channel_id=channel.id, author_id=viewer.id, content=data.question)
    db.add(post); db.flush()
    closes_at = datetime.now(timezone.utc) + timedelta(hours=data.duration_hours) if data.duration_hours else None
    poll = ChannelPoll(post_id=post.id, question=data.question, closes_at=closes_at)
    db.add(poll); db.flush()
    db.add_all([ChannelPollOption(poll_id=poll.id, label=label) for label in data.options])
    db.commit(); db.refresh(post); db.refresh(poll)
    return {"id": post.id, "content": post.content, "created_at": post.created_at, "author": viewer.username, "comments_count": 0, "poll": _poll_out(db, poll, viewer.id)}


def vote_channel_poll(slug: str, channel_id: int, poll_id: int, data: ChannelPollVoteIn, db: Session, viewer: User):
    _, channel, membership = _context(slug, channel_id, db, viewer)
    if not membership:
        raise HTTPException(403, "Rejoignez la communauté pour voter.")
    poll = db.scalar(select(ChannelPoll).join(ChannelPost, ChannelPost.id == ChannelPoll.post_id).where(ChannelPoll.id == poll_id, ChannelPost.channel_id == channel.id))
    if not poll:
        raise HTTPException(404, "Sondage introuvable.")
    closes_at = poll.closes_at
    if closes_at and closes_at.tzinfo is None:
        closes_at = closes_at.replace(tzinfo=timezone.utc)
    if closes_at and closes_at <= datetime.now(timezone.utc):
        raise HTTPException(409, "Ce sondage est terminé.")
    option = db.scalar(select(ChannelPollOption).where(ChannelPollOption.id == data.option_id, ChannelPollOption.poll_id == poll.id))
    if not option:
        raise HTTPException(422, "Choix invalide pour ce sondage.")
    vote = db.scalar(select(ChannelPollVote).where(ChannelPollVote.poll_id == poll.id, ChannelPollVote.user_id == viewer.id))
    if vote:
        vote.option_id = option.id
        vote.created_at = datetime.now(timezone.utc)
    else:
        db.add(ChannelPollVote(poll_id=poll.id, option_id=option.id, user_id=viewer.id))
    db.commit()
    return _poll_out(db, poll, viewer.id)


def list_channel_members(slug: str, channel_id: int, db: Session, viewer: User):
    _, channel, membership = _context(slug, channel_id, db, viewer)
    if not membership or membership.role not in {"owner", "admin", "moderator"}:
        raise HTTPException(403, "La liste des membres du canal est réservée aux responsables.")
    rows = db.scalars(select(ChannelMember).where(ChannelMember.channel_id == channel.id).order_by(ChannelMember.joined_at)).all()
    return [{"username": person.username, "display_name": person.display_name, "avatar_url": person.avatar_url} for row in rows if (person := db.get(User, row.user_id))]


def add_channel_member(slug: str, channel_id: int, username: str, db: Session, viewer: User):
    community, channel, membership = _context(slug, channel_id, db, viewer)
    if not membership or membership.role not in {"owner", "admin"}:
        raise HTTPException(403, "Seuls le propriétaire et les administrateurs peuvent inviter dans un canal privé.")
    if not channel.is_private:
        raise HTTPException(409, "Les invitations individuelles sont réservées aux canaux privés.")
    target = db.scalar(select(User).where(func.lower(User.username) == username.lower()))
    if not target or not db.scalar(select(CommunityMember.id).where(CommunityMember.community_id == community.id, CommunityMember.user_id == target.id)):
        raise HTTPException(404, "Ce profil doit d'abord être membre de la communauté.")
    exists = db.scalar(select(ChannelMember.id).where(ChannelMember.channel_id == channel.id, ChannelMember.user_id == target.id))
    if not exists:
        db.add(ChannelMember(channel_id=channel.id, user_id=target.id, added_by_id=viewer.id))
        db.commit()
    return {"username": target.username, "joined": True}


def remove_channel_member(slug: str, channel_id: int, username: str, db: Session, viewer: User):
    community, channel, membership = _context(slug, channel_id, db, viewer)
    if not membership or membership.role not in {"owner", "admin"}:
        raise HTTPException(403, "Seuls le propriétaire et les administrateurs peuvent gérer l'accès au canal.")
    if not channel.is_private:
        raise HTTPException(409, "Les accès individuels sont réservés aux canaux privés.")
    target = db.scalar(select(User).where(func.lower(User.username) == username.lower()))
    channel_member = db.scalar(select(ChannelMember).where(ChannelMember.channel_id == channel.id, ChannelMember.user_id == target.id)) if target else None
    if not channel_member:
        raise HTTPException(404, "Membre du canal introuvable.")
    if target.id == viewer.id or (db.scalar(select(CommunityMember.role).where(CommunityMember.community_id == community.id, CommunityMember.user_id == target.id)) in {"owner", "admin", "moderator"}):
        raise HTTPException(403, "Un responsable de la communauté conserve toujours l'accès au canal.")
    db.delete(channel_member)
    db.commit()
    return {"removed": True}


def _channel_post(slug: str, channel_id: int, post_id: int, db: Session, viewer: User):
    _context(slug, channel_id, db, viewer)
    post = db.scalar(select(ChannelPost).where(ChannelPost.id == post_id, ChannelPost.channel_id == channel_id))
    if not post:
        raise HTTPException(404, "Publication introuvable.")
    return post


def list_channel_comments(slug: str, channel_id: int, post_id: int, db: Session, viewer: User):
    post = _channel_post(slug, channel_id, post_id, db, viewer)
    rows = db.scalars(select(ChannelComment).where(ChannelComment.post_id == post.id).order_by(ChannelComment.created_at)).all()
    return [{"id": row.id, "content": row.content, "author": db.get(User, row.author_id).username, "created_at": row.created_at, "is_mine": row.author_id == viewer.id} for row in rows]


def create_channel_comment(slug: str, channel_id: int, post_id: int, data: ChannelCommentIn, db: Session, viewer: User):
    community, _, membership = _context(slug, channel_id, db, viewer)
    if not membership:
        raise HTTPException(403, "Rejoignez la communauté avant de commenter.")
    post = _channel_post(slug, channel_id, post_id, db, viewer)
    row = ChannelComment(post_id=post.id, author_id=viewer.id, content=data.content)
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "content": row.content, "author": viewer.username, "created_at": row.created_at, "is_mine": True}


def delete_channel_comment(slug: str, channel_id: int, post_id: int, comment_id: int, db: Session, viewer: User):
    _, _, membership = _context(slug, channel_id, db, viewer)
    post = _channel_post(slug, channel_id, post_id, db, viewer)
    comment = db.scalar(select(ChannelComment).where(ChannelComment.id == comment_id, ChannelComment.post_id == post.id))
    if not comment:
        raise HTTPException(404, "Commentaire introuvable.")
    if comment.author_id != viewer.id and (not membership or membership.role not in {"owner", "admin", "moderator"}):
        raise HTTPException(403, "Seuls l'auteur et les responsables peuvent supprimer ce commentaire.")
    db.delete(comment)
    db.commit()
    return {"deleted": True}

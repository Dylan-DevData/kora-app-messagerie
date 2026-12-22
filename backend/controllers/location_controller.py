from datetime import datetime, timedelta, timezone
from math import asin, cos, radians, sin, sqrt

from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from models.block import Block
from models.follow import Follow
from models.location import LocationShare, LocationShareViewer
from models.user import User
from schemas.location import LocationShareIn


def _blocked_ids(db: Session, user_id: int) -> set[int]:
    blocked = set(db.scalars(select(Block.blocked_id).where(Block.blocker_id == user_id)).all())
    blocked.update(db.scalars(select(Block.blocker_id).where(Block.blocked_id == user_id)).all())
    return blocked


def _rounded_position(latitude: float, longitude: float, precision_m: int) -> tuple[float, float]:
    latitude_step = precision_m / 111_320
    longitude_step = precision_m / (111_320 * max(abs(cos(radians(latitude))), 0.01))
    return (
        round(latitude / latitude_step) * latitude_step,
        round(longitude / longitude_step) * longitude_step,
    )


def list_followers(db: Session, viewer: User):
    blocked = _blocked_ids(db, viewer.id)
    follower_ids = select(Follow.follower_id).where(Follow.followed_id == viewer.id)
    people = db.scalars(select(User).where(User.id.in_(follower_ids), User.id.not_in(blocked)).order_by(User.username).limit(100)).all()
    return [{"username": person.username, "display_name": person.display_name, "avatar_url": person.avatar_url} for person in people]


def set_share(data: LocationShareIn, db: Session, viewer: User):
    now = datetime.now(timezone.utc)
    row = db.scalar(select(LocationShare).where(LocationShare.user_id == viewer.id))
    if not row:
        row = LocationShare(user_id=viewer.id, latitude=data.latitude, longitude=data.longitude, visibility=data.visibility, precision_m=data.precision_m, expires_at=now)
        db.add(row)
        db.flush()

    selected_ids: set[int] = set()
    if data.visibility == "selected":
        if not data.visible_to:
            raise HTTPException(422, "Choisissez au moins un abonné autorisé à voir votre position.")
        followers = db.scalars(
            select(User).join(Follow, Follow.follower_id == User.id)
            .where(Follow.followed_id == viewer.id, User.username.in_(data.visible_to))
        ).all()
        selected_ids = {person.id for person in followers if person.id not in _blocked_ids(db, viewer.id)}
        if len(selected_ids) != len(set(data.visible_to)):
            raise HTTPException(422, "La liste contient un profil qui ne vous suit pas ou qui est bloqué.")
        db.query(LocationShareViewer).filter(LocationShareViewer.share_id == row.id).delete(synchronize_session=False)

    row.latitude, row.longitude = _rounded_position(data.latitude, data.longitude, data.precision_m)
    row.visibility = data.visibility
    row.precision_m = data.precision_m
    row.expires_at = now + timedelta(minutes=data.duration_minutes)
    if data.visibility == "selected":
        db.add_all(LocationShareViewer(share_id=row.id, user_id=user_id) for user_id in selected_ids)
    else:
        db.query(LocationShareViewer).filter(LocationShareViewer.share_id == row.id).delete(synchronize_session=False)
    db.commit()
    db.refresh(row)
    return {"sharing": True, "visibility": row.visibility, "precision_m": row.precision_m, "expires_at": row.expires_at, "visible_to": sorted(data.visible_to) if data.visibility == "selected" else []}


def stop_share(db: Session, viewer: User):
    row = db.scalar(select(LocationShare).where(LocationShare.user_id == viewer.id))
    if row:
        db.delete(row)
        db.commit()
    return {"sharing": False}


def my_share(db: Session, viewer: User):
    row = db.scalar(select(LocationShare).where(LocationShare.user_id == viewer.id, LocationShare.expires_at > datetime.now(timezone.utc)))
    if not row:
        return {"sharing": False, "visibility": None, "precision_m": None, "expires_at": None, "visible_to": [], "latitude": None, "longitude": None}
    names = db.scalars(
        select(User.username).join(LocationShareViewer, LocationShareViewer.user_id == User.id)
        .where(LocationShareViewer.share_id == row.id).order_by(User.username)
    ).all()
    return {"sharing": True, "visibility": row.visibility, "precision_m": row.precision_m, "expires_at": row.expires_at, "visible_to": names, "latitude": row.latitude, "longitude": row.longitude}


def nearby(radius_km: float, db: Session, viewer: User):
    origin = db.scalar(select(LocationShare).where(LocationShare.user_id == viewer.id, LocationShare.expires_at > datetime.now(timezone.utc)))
    if not origin:
        raise HTTPException(400, "Activez votre partage de position pour chercher à proximité.")
    followed_ids = select(Follow.followed_id).where(Follow.follower_id == viewer.id)
    blocked_ids = _blocked_ids(db, viewer.id)
    rows = db.scalars(
        select(LocationShare).where(
            LocationShare.user_id != viewer.id,
            LocationShare.expires_at > datetime.now(timezone.utc),
            LocationShare.user_id.in_(followed_ids),
            LocationShare.user_id.not_in(blocked_ids),
            or_(
                LocationShare.visibility == "followers",
                select(LocationShareViewer.id).where(
                    LocationShareViewer.share_id == LocationShare.id,
                    LocationShareViewer.user_id == viewer.id,
                ).exists(),
            ),
        )
    ).all()
    result = []
    for row in rows:
        lat1, lat2 = radians(origin.latitude), radians(row.latitude)
        dlat = lat2 - lat1
        dlon = radians(row.longitude - origin.longitude)
        a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
        distance = 6371 * 2 * asin(sqrt(a))
        if distance <= radius_km:
            person = db.get(User, row.user_id)
            result.append({"username": person.username, "display_name": person.display_name, "distance_km": round(distance, 1), "latitude": row.latitude, "longitude": row.longitude})
    return sorted(result, key=lambda item: item["distance_km"])

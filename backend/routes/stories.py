from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
from controllers.story_controller import create_story, delete_story, list_stories
from db.database import get_db
from middleware.auth_middleware import current_user
from models.user import User
from schemas.story import StoryIn

router = APIRouter(prefix="/stories", tags=["stories"])

@router.get("")
def index(db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return list_stories(db, viewer)

@router.post("", status_code=201)
def create(data: StoryIn, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    return create_story(data, db, viewer)

@router.delete("/{story_id}", status_code=204)
def delete(story_id: int, db: Session = Depends(get_db), viewer: User = Depends(current_user)):
    delete_story(story_id, db, viewer)
    return Response(status_code=204)

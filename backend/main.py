from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from config import settings
from db.database import SessionLocal
from models import User, Post
from routes import api_router
from middleware.auth_middleware import hash_password

app = FastAPI(title="KORA API", version="0.1.0", description="API de la plateforme sociale KORA, faite au Cameroun")
if settings.environment == "development":
    upload_dir = Path(__file__).resolve().parent / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=upload_dir), name="uploads")
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_origin], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(api_router, prefix="/api/v1")

@app.on_event("startup")
def startup():
    if settings.environment != "development": return
    with SessionLocal() as db:
        if db.scalar(select(User.id).limit(1)): return
        people = [User(email="aya@koneya.local", username="aya_mboa", display_name="Aya Mboa", bio="Entre Douala et Yaoundé · passionnée de cuisine locale", password_hash=hash_password("koneya-demo")), User(email="samuel@koneya.local", username="samuel_n", display_name="Samuel N.", bio="Photographie et vie à Buea", password_hash=hash_password("koneya-demo")), User(email="grace@koneya.local", username="grace_k", display_name="Grâce K.", bio="Créatrice · Douala", password_hash=hash_password("koneya-demo"))]
        db.add_all(people); db.commit()
        db.add_all([Post(author_id=people[0].id, content="Bonjour KORA 👋 Heureuse de retrouver ici des voix de Douala, Buea et partout au pays."), Post(author_id=people[1].id, content="Un nouveau jour à Buea. Qu’est-ce qui vous inspire cette semaine ?")]); db.commit()

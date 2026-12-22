import base64
import binascii
from io import BytesIO
from pathlib import Path
from uuid import uuid4
from fastapi import HTTPException
from PIL import Image, UnidentifiedImageError
from config import settings
from models.user import User
from schemas.upload import ImageUploadIn

MAX_IMAGE_BYTES = 4 * 1024 * 1024
UPLOAD_DIR = Path(__file__).resolve().parents[1] / "uploads"
MAGIC = {"image/png": (b"\x89PNG\r\n\x1a\n", ".png"), "image/jpeg": (b"\xff\xd8\xff", ".jpg"), "image/webp": (b"RIFF", ".webp")}

def save_image(data: ImageUploadIn):
    if settings.environment != "development":
        raise HTTPException(503, "Le stockage local d’images est limité au développement.")
    try:
        raw = base64.b64decode(data.content_base64, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(422, "Le fichier image est invalide.")
    if len(raw) > MAX_IMAGE_BYTES:
        raise HTTPException(413, "L’image doit faire 4 Mo maximum.")
    signature, extension = MAGIC[data.media_type]
    if not raw.startswith(signature) or (data.media_type == "image/webp" and raw[8:12] != b"WEBP"):
        raise HTTPException(415, "Le contenu du fichier ne correspond pas à son type déclaré.")
    try:
        with Image.open(BytesIO(raw)) as image:
            if image.format != {"image/png":"PNG", "image/jpeg":"JPEG", "image/webp":"WEBP"}[data.media_type]:
                raise HTTPException(415, "Le format réel de l’image ne correspond pas au type déclaré.")
            if image.width > 8000 or image.height > 8000 or image.width * image.height > 40_000_000:
                raise HTTPException(413, "Les dimensions de l’image sont trop grandes.")
            image.verify()
    except (UnidentifiedImageError, OSError, ValueError):
        raise HTTPException(415, "Le fichier ne contient pas une image valide.")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid4().hex}{extension}"
    (UPLOAD_DIR / filename).write_bytes(raw)
    return {"url": f"/uploads/{filename}", "bytes": len(raw)}

def save_avatar(data: ImageUploadIn, viewer: User):
    result = save_image(data)
    viewer.avatar_url = result["url"]
    return {"avatar_url": viewer.avatar_url, "bytes": result["bytes"]}

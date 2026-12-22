from fastapi import APIRouter
from routes.auth import router as auth_router
from routes.users import router as users_router
from routes.posts import router as posts_router
from routes.reports import router as reports_router
from routes.communities import router as communities_router
from routes.events import router as events_router
from routes.location import router as location_router
from routes.listings import router as listings_router
from routes.blocks import router as blocks_router
from routes.stories import router as stories_router
from routes.bots import router as bots_router
from routes.admin import router as admin_router
from routes.channels import router as channels_router
from routes.notifications import router as notifications_router
from routes.uploads import router as uploads_router
api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(posts_router)
api_router.include_router(reports_router)
api_router.include_router(communities_router)
api_router.include_router(events_router)
api_router.include_router(location_router)
api_router.include_router(listings_router)
api_router.include_router(blocks_router)
api_router.include_router(stories_router)
api_router.include_router(bots_router)
api_router.include_router(admin_router)
api_router.include_router(channels_router)
api_router.include_router(notifications_router)
api_router.include_router(uploads_router)
@api_router.get("/health", tags=["santé"])
def health(): return {"status": "ok"}

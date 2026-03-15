"""
API Routes - Central router configuration.

This module creates the main API router that combines all sub-routers
with the /api prefix.
"""

from fastapi import APIRouter

from app.api.routes.admin import router as admin_router
from app.api.routes.admin_users import router as admin_users_router
from app.api.routes.auth import router as auth_router
from app.api.routes.avatars import router as avatars_router
from app.api.routes.events import router as events_router
from app.api.routes.files import router as files_router
from app.api.routes.groups import router as groups_router
from app.api.routes.periods import router as periods_router

# Main API router that combines all sub-routers
api_router = APIRouter()

# Register all API routers
api_router.include_router(admin_router)
api_router.include_router(admin_users_router)
api_router.include_router(auth_router)
api_router.include_router(avatars_router)
api_router.include_router(events_router)
api_router.include_router(files_router)
api_router.include_router(groups_router)
api_router.include_router(periods_router)

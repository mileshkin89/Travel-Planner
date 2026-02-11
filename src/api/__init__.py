from src.api.auth import router as auth_router
from src.api.places_external import router as places_external_router
from src.api.places import router as places_router
from src.api.projects import router as projects_router

__all__ = ["auth_router", "places_external_router", "places_router", "projects_router"]

from src.api.places_external import router as places_external_router
from src.api.places import router as places_router
from src.api.projects import router as projects_router

__all__ = ["places_external_router", "places_router", "projects_router"]

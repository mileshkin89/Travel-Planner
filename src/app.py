"""Travel Planner API application."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.api import auth_router, places_external_router, places_router, projects_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="Travel Planner API",
    description="API for managing travel projects and places from Art Institute of Chicago. "
    "Create projects, add artworks as places, track notes and visited status.",
    version="0.1.0",
    lifespan=lifespan,
    openapi_tags=[
        {"name": "Auth", "description": "User registration and current user (HTTP Basic Auth)"},
        {"name": "Projects", "description": "Travel project CRUD operations"},
        {"name": "Places", "description": "Places within projects (notes, visited status)"},
        {"name": "Places (External API)", "description": "Search and fetch places from Art Institute of Chicago API"},
    ],
)

app.include_router(auth_router, prefix="/api")
app.include_router(projects_router, prefix="/api")
app.include_router(places_router, prefix="/api")
app.include_router(places_external_router, prefix="/api")


@app.get(
    "/",
    tags=["Health"],
    summary="Health check",
    response_description="API status",
)
async def read_root():
    """Health check endpoint to verify API availability."""
    return {"message": "Travel Planner API is running"}

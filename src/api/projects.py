"""API for managing travel projects."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query

from src.auth import get_current_user
from src.database.db import get_db_depends
from src.database.models import User
from src.exceptions import (
    ArtworkNotFoundError,
    DuplicatePlaceError,
    ProjectHasVisitedPlacesError,
    ProjectPlacesLimitError,
)
from src.schemas import (
    ProjectCreate,
    ProjectListPaginatedResponse,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)
from src.services.project_service import (
    create_project,
    delete_project,
    get_project_with_places,
    list_projects,
    update_project,
)

router = APIRouter(prefix="/projects", tags=["Projects"])


def _project_to_response(project) -> dict:
    """Convert Project model to response dict with completed field."""
    places = getattr(project, "places", [])
    completed = bool(places) and all(p.visited for p in places)
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "start_date": project.start_date,
        "completed": completed,
        "places": [
            {
                "id": p.id,
                "external_id": p.external_id,
                "name": p.name,
                "description": p.description,
                "notes": p.notes,
                "visited": p.visited,
                "visited_at": p.visited_at,
                "project_id": p.project_id,
                "created_at": p.created_at,
                "updated_at": p.updated_at,
            }
            for p in places
        ],
        "created_at": project.created_at,
        "updated_at": project.updated_at,
    }


def _project_to_list_response(project) -> dict:
    """Convert Project to summary response for list endpoints."""
    places = getattr(project, "places", [])
    visited_count = sum(1 for p in places if p.visited)
    completed = bool(places) and all(p.visited for p in places)
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "start_date": project.start_date,
        "completed": completed,
        "places_count": len(places),
        "visited_count": visited_count,
        "created_at": project.created_at,
        "updated_at": project.updated_at,
    }


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=201,
    summary="Create project",
    response_description="Created project with optional places",
    responses={
        400: {"description": "Bad request - invalid places, duplicates, or limit exceeded"},
    },
)
async def create_project_endpoint(
    data: ProjectCreate,
    db=Depends(get_db_depends),
    _user: User = Depends(get_current_user),
):
    """Create a travel project.

    May include places from Art Institute API (1-10). Places are validated against
    the external API before creation. Project is marked completed when all places
    are visited.
    """
    try:
        project = await create_project(db, data)
        return _project_to_response(project)
    except (ArtworkNotFoundError, DuplicatePlaceError, ProjectPlacesLimitError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.get(
    "",
    response_model=ProjectListPaginatedResponse,
    summary="List projects",
    response_description="Paginated list of travel projects",
)
async def list_projects_endpoint(
    db=Depends(get_db_depends),
    _user: User = Depends(get_current_user),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
    completed: bool | None = Query(None, description="Filter by completion status"),
    name: str | None = Query(None, description="Filter by name (partial match)"),
    start_date_from: date | None = Query(None, description="Filter by start date (from)"),
    start_date_to: date | None = Query(None, description="Filter by start date (to)"),
):
    """List travel projects with pagination and filters.

    Returns projects sorted by creation date (newest first).
    Supports filtering by completed status, name, and start date range.
    """
    projects, total = await list_projects(
        db,
        page=page,
        limit=limit,
        completed=completed,
        name=name,
        start_date_from=start_date_from,
        start_date_to=start_date_to,
    )
    total_pages = (total + limit - 1) // limit if total > 0 else 1
    return {
        "data": [_project_to_list_response(p) for p in projects],
        "pagination": {
            "total": total,
            "page": page,
            "limit": limit,
            "total_pages": total_pages,
        },
    }


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Get project by ID",
    response_description="Project with nested places",
    responses={404: {"description": "Project not found"}},
)
async def get_project_endpoint(
    project_id: int,
    db=Depends(get_db_depends),
    _user: User = Depends(get_current_user),
):
    """Fetch a single travel project by ID with all its places."""
    project = await get_project_with_places(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return _project_to_response(project)


@router.put(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Update project",
    response_description="Updated project",
    responses={404: {"description": "Project not found"}},
)
async def update_project_endpoint(
    project_id: int,
    data: ProjectUpdate,
    db=Depends(get_db_depends),
    _user: User = Depends(get_current_user),
):
    """Update project name, description, and/or start date."""
    project = await update_project(db, project_id, data)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    project = await get_project_with_places(db, project_id)
    return _project_to_response(project)


@router.delete(
    "/{project_id}",
    status_code=204,
    summary="Delete project",
    responses={
        400: {"description": "Cannot delete - project has visited places"},
        404: {"description": "Project not found"},
    },
)
async def delete_project_endpoint(
    project_id: int,
    db=Depends(get_db_depends),
    _user: User = Depends(get_current_user),
):
    """Delete a project.

    Fails if any place in the project is marked as visited.
    """
    try:
        deleted = await delete_project(db, project_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Project not found")
    except ProjectHasVisitedPlacesError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

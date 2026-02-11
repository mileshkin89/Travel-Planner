"""API for managing places within travel projects."""

from fastapi import APIRouter, Depends, HTTPException, Query

from src.auth import get_current_user
from src.database.db import get_db_depends
from src.database.models import User
from src.exceptions import (
    ArtworkNotFoundError,
    DuplicatePlaceError,
    ProjectNotFoundError,
    ProjectPlacesLimitError,
)
from src.schemas import AddPlaceRequest, PlaceListPaginatedResponse, PlaceResponse, PlaceUpdate
from src.services.project_service import (
    add_place_to_project,
    get_place,
    list_places,
    update_place,
)

router = APIRouter(tags=["Places"])


@router.post(
    "/projects/{project_id}/places",
    response_model=PlaceResponse,
    status_code=201,
    summary="Add place to project",
    response_description="Created place with metadata from Art Institute API",
    responses={
        400: {"description": "Bad request - duplicate place or limit exceeded"},
        404: {"description": "Project or artwork not found"},
    },
)
async def add_place_endpoint(
    project_id: int,
    data: AddPlaceRequest,
    db=Depends(get_db_depends),
    _user: User = Depends(get_current_user),
):
    """Add a place to a project.

    The place must exist in Art Institute of Chicago API (use external_id from search results).
    Project limit is 10 places. Duplicate external_id within the same project is not allowed.
    """
    try:
        place = await add_place_to_project(db, project_id, data.external_id)
        return PlaceResponse.model_validate(place)
    except ProjectNotFoundError:
        raise HTTPException(status_code=404, detail="Project not found")
    except ArtworkNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except (DuplicatePlaceError, ProjectPlacesLimitError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.get(
    "/projects/{project_id}/places",
    response_model=PlaceListPaginatedResponse,
    summary="List places in project",
    response_description="Paginated list of places in the project",
)
async def list_places_endpoint(
    project_id: int,
    db=Depends(get_db_depends),
    _user: User = Depends(get_current_user),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
    visited: bool | None = Query(None, description="Filter by visited status"),
    name: str | None = Query(None, description="Filter by name (partial match)"),
):
    """List places in a project with pagination and filters.

    Returns places ordered by ID.
    Supports filtering by visited status and name.
    """
    places, total = await list_places(
        db,
        project_id,
        page=page,
        limit=limit,
        visited=visited,
        name=name,
    )
    total_pages = (total + limit - 1) // limit if total > 0 else 1
    return {
        "data": [PlaceResponse.model_validate(p) for p in places],
        "pagination": {
            "total": total,
            "page": page,
            "limit": limit,
            "total_pages": total_pages,
        },
    }


@router.get(
    "/projects/{project_id}/places/{place_id}",
    response_model=PlaceResponse,
    summary="Get place by ID",
    response_description="Place details",
    responses={404: {"description": "Place not found"}},
)
async def get_place_endpoint(
    project_id: int,
    place_id: int,
    db=Depends(get_db_depends),
    _user: User = Depends(get_current_user),
):
    """Fetch a single place within a project by ID."""
    place = await get_place(db, project_id, place_id)
    if not place:
        raise HTTPException(status_code=404, detail="Place not found")
    return PlaceResponse.model_validate(place)


@router.patch(
    "/projects/{project_id}/places/{place_id}",
    response_model=PlaceResponse,
    summary="Update place",
    response_description="Updated place",
    responses={404: {"description": "Place not found"}},
)
async def update_place_endpoint(
    project_id: int,
    place_id: int,
    data: PlaceUpdate,
    db=Depends(get_db_depends),
    _user: User = Depends(get_current_user),
):
    """Update place notes and/or visited status.

    When marking as visited, visited_at is set automatically.
    """
    place = await update_place(db, project_id, place_id, data)
    if not place:
        raise HTTPException(status_code=404, detail="Place not found")
    return PlaceResponse.model_validate(place)

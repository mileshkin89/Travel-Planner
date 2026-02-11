"""API for fetching places (artworks) from Art Institute of Chicago API."""

from fastapi import APIRouter, Depends, HTTPException, Query

from src.auth import get_current_user
from src.database.models import User
from src.exceptions import ArtworkNotFoundError
from src.services.artic_api import get_artic_client

router = APIRouter(prefix="/places", tags=["Places (External API)"])


@router.get(
    "/search",
    summary="Search places",
    response_description="Paginated list of artworks matching the query",
)
async def search_places(
    q: str = Query(..., min_length=1, description="Search query string"),
    limit: int = Query(12, ge=1, le=100, description="Number of results per page"),
    page: int = Query(1, ge=1, description="Page number (1-based)"),
    _user: User = Depends(get_current_user),
):
    """Search artworks in Art Institute of Chicago API.

    Use this endpoint to discover artworks that can be added to travel projects.
    Results are paginated and include artwork metadata (title, description, artist, etc.).
    """
    client = get_artic_client()
    result = await client.search_artworks(query=q, limit=limit, page=page)
    return {
        "data": [artwork.model_dump() for artwork in result["data"]],
        "pagination": result["pagination"],
    }


@router.get(
    "/{artwork_id}",
    summary="Get place by ID",
    response_description="Artwork details from Art Institute of Chicago API",
)
async def get_place(
    artwork_id: str,
    _user: User = Depends(get_current_user),
):
    """Fetch a single artwork by ID from Art Institute of Chicago API.

    Use to verify place existence before adding it to a project.
    Returns 404 if the artwork is not found.
    """
    client = get_artic_client()
    try:
        artwork = await client.get_artwork(artwork_id)
        return artwork.model_dump()
    except ArtworkNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e

"""Art Institute of Chicago API client.

Documentation: https://api.artic.edu/docs/#collections
Places in this application correspond to artworks in the museum API.
"""

from functools import lru_cache
from typing import Any

import httpx

from src.exceptions import ArticApiError, ArtworkNotFoundError
from src.schemas import ArtworkData
from src.settings import settings


class ArticApiClient:
    """Client for Art Institute of Chicago API."""

    def __init__(
        self,
        base_url: str | None = None,
        timeout: float = 10.0,
        user_agent: str | None = None,
    ) -> None:
        self.base_url = (base_url or settings.ARTIC_API_BASE_URL).rstrip("/")
        self.timeout = timeout
        self.headers = {"AIC-User-Agent": user_agent or settings.ARTIC_USER_AGENT}

    async def get_artwork(self, artwork_id: str | int) -> ArtworkData:
        """Fetch artwork by ID.

        Used to verify place existence before adding to a project.

        Args:
            artwork_id: Artwork ID (string or integer).

        Returns:
            ArtworkData with artwork details.

        Raises:
            ArtworkNotFoundError: If artwork is not found (404).
            ArticApiError: On other API errors.
        """
        url = f"{self.base_url}/artworks/{artwork_id}"
        params = {"fields": settings.ARTIC_API_FIELDS}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url, params=params, headers=self.headers)

            if response.status_code == 404:
                raise ArtworkNotFoundError(
                    f"Artwork with ID {artwork_id} not found in Art Institute of Chicago API"
                )

            response.raise_for_status()
            data = response.json()

        artwork_data = data.get("data")
        if not artwork_data:
            raise ArticApiError("API returned empty response")

        return ArtworkData.model_validate(artwork_data)

    async def artwork_exists(self, artwork_id: str | int) -> bool:
        """Check if artwork with given ID exists in the API."""
        try:
            await self.get_artwork(artwork_id)
            return True
        except ArtworkNotFoundError:
            return False

    async def get_artworks_by_ids(self, artwork_ids: list[str | int]) -> list[ArtworkData]:
        """Fetch multiple artworks by ID in a single request.

        API supports ids parameter for batch requests.
        """
        if not artwork_ids:
            return []

        ids_str = ",".join(str(i) for i in artwork_ids)
        url = f"{self.base_url}/artworks"
        params = {"ids": ids_str, "fields": settings.ARTIC_API_FIELDS}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url, params=params, headers=self.headers)
            response.raise_for_status()
            data = response.json()

        items = data.get("data") or []
        return [ArtworkData.model_validate(item) for item in items if item]

    async def search_artworks(
        self,
        query: str,
        limit: int = 12,
        page: int = 1,
    ) -> dict[str, Any]:
        """Search artworks by text query.

        Args:
            query: Search query string.
            limit: Number of results per page (max 100).
            page: Page number (1-based).

        Returns:
            Dict with keys: data (list[ArtworkData]), pagination.
        """
        url = f"{self.base_url}/artworks/search"
        params = {
            "q": query,
            "limit": min(limit, 100),
            "page": page,
            "fields": settings.ARTIC_API_FIELDS,
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url, params=params, headers=self.headers)
            response.raise_for_status()
            data = response.json()

        raw_data = data.get("data") or []
        pagination = data.get("pagination") or {}

        artworks = []
        for item in raw_data:
            artwork_dict = {
                "id": item.get("id"),
                "title": item.get("title", ""),
                "description": item.get("description"),
                "artist_display": item.get("artist_display"),
                "date_display": item.get("date_display"),
            }
            if artwork_dict["id"] is not None:
                artworks.append(ArtworkData.model_validate(artwork_dict))

        return {"data": artworks, "pagination": pagination}


@lru_cache
def get_artic_client() -> ArticApiClient:
    """Return singleton Artic API client (for dependency injection)."""
    return ArticApiClient()

"""Pydantic schemas for Travel Planner API."""

from datetime import date, datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


# --- User / Auth ---


class UserCreate(BaseModel):
    """Request body for user registration."""

    username: str = Field(..., min_length=1, max_length=255, description="Login name (unique)")
    password: str = Field(..., min_length=6, description="Password (min 6 characters)")


class UserResponse(BaseModel):
    """User data returned by the API (e.g. after registration or from GET /auth/me)."""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., description="User ID")
    username: str = Field(..., description="Login name")
    created_at: datetime = Field(..., description="Account creation timestamp (UTC)")


# --- Pagination ---


class PaginationParams(BaseModel):
    """Pagination query parameters."""

    page: int = Field(1, ge=1, description="Page number (1-based)")
    limit: int = Field(10, ge=1, le=100, description="Items per page")


class PaginationMeta(BaseModel):
    """Pagination metadata in list responses."""

    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")


class PaginatedResponse(BaseModel, Generic[T]):
    """Paginated list response."""

    data: list[T] = Field(..., description="List of items")
    pagination: PaginationMeta = Field(..., description="Pagination metadata")


# --- Art Institute of Chicago API ---


class ArtworkData(BaseModel):
    """Artwork data from Art Institute of Chicago API."""

    id: int = Field(..., description="Artwork ID (used as external_id for places)")
    title: str = Field(..., description="Artwork title")
    description: str | None = Field(None, description="Artwork description")
    artist_display: str | None = Field(None, description="Artist information")
    date_display: str | None = Field(None, description="Artwork date")

    @property
    def external_id(self) -> str:
        """String representation of ID for use as external_id in Place."""
        return str(self.id)

    def to_place_data(self) -> dict[str, Any]:
        """Convert artwork data to Place creation format."""
        return {
            "external_id": self.external_id,
            "name": self.title,
            "description": self.description or None,
        }


# --- Place ---


class PlaceBase(BaseModel):
    """Base place fields."""

    external_id: str = Field(..., description="ID from Art Institute of Chicago API")
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None


class PlaceCreate(PlaceBase):
    """Place creation payload (data from Artic API)."""

    pass


class PlaceUpdate(BaseModel):
    """Place update payload. Only notes and visited status can be updated."""

    notes: str | None = None
    visited: bool | None = None


class AddPlaceRequest(BaseModel):
    """Request body for adding a place to a project."""

    external_id: str = Field(..., description="Artwork ID from Art Institute of Chicago API")


class PlaceResponse(PlaceBase):
    """Place response model."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    notes: str | None = None
    visited: bool
    visited_at: datetime | None = None
    project_id: int
    created_at: datetime
    updated_at: datetime


class PlaceListPaginatedResponse(BaseModel):
    """Paginated list of places."""

    data: list[PlaceResponse] = Field(..., description="List of places")
    pagination: PaginationMeta = Field(..., description="Pagination metadata")


# --- Project ---


class ProjectBase(BaseModel):
    """Base project fields."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    start_date: date | None = None


class ProjectCreate(ProjectBase):
    """Project creation payload. May include places (0-10) or create empty and add later."""

    places: list[PlaceCreate] = Field(
        default_factory=list,
        max_length=10,
        description="Places from Art Institute API (max 10)",
    )


class ProjectUpdate(ProjectBase):
    """Project update payload."""

    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    start_date: date | None = None


class PlaceInProjectResponse(PlaceResponse):
    """Place in project context."""

    pass


class ProjectResponse(ProjectBase):
    """Project response model with nested places."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    completed: bool = Field(description="True when all places are marked as visited")
    places: list[PlaceResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ProjectListResponse(ProjectBase):
    """Project summary for list endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    completed: bool
    places_count: int
    visited_count: int
    created_at: datetime
    updated_at: datetime


class ProjectListPaginatedResponse(BaseModel):
    """Paginated list of projects."""

    data: list[ProjectListResponse] = Field(..., description="List of projects")
    pagination: PaginationMeta = Field(..., description="Pagination metadata")

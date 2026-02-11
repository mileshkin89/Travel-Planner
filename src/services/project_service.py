"""Business logic for projects and places."""

from datetime import date, datetime
from typing import Sequence

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.database.models import Place, Project
from src.exceptions import (
    ArtworkNotFoundError,
    DuplicatePlaceError,
    ProjectHasVisitedPlacesError,
    ProjectNotFoundError,
    ProjectPlacesLimitError,
)
from src.schemas import PlaceCreate, PlaceUpdate, ProjectCreate, ProjectUpdate
from src.services.artic_api import get_artic_client

MIN_PLACES = 1
MAX_PLACES = 10


# --- Project ---


async def create_project(db: AsyncSession, data: ProjectCreate) -> Project:
    """Create a project, optionally with places."""
    artic = get_artic_client()

    # Validate places: check Artic API and uniqueness
    external_ids = [p.external_id for p in data.places]
    if external_ids:
        unique_ids = list(dict.fromkeys(external_ids))
        if len(unique_ids) != len(external_ids):
            raise DuplicatePlaceError("Duplicate external_id in places list")

        artworks = await artic.get_artworks_by_ids(unique_ids)
        found_ids = {str(a.id) for a in artworks}
        missing = [eid for eid in unique_ids if eid not in found_ids]
        if missing:
            raise ArtworkNotFoundError(f"Places not found in Art Institute API: {missing}")

        if len(data.places) > MAX_PLACES:
            raise ProjectPlacesLimitError(f"Maximum {MAX_PLACES} places per project")

    project = Project(
        name=data.name,
        description=data.description,
        start_date=data.start_date,
    )
    db.add(project)
    await db.flush()

    artwork_map = (
        {a.external_id: a for a in (await artic.get_artworks_by_ids(external_ids))}
        if external_ids
        else {}
    )

    for p in data.places:
        artwork = artwork_map.get(p.external_id)
        place_data = artwork.to_place_data() if artwork else p.model_dump()
        place = Place(
            project_id=project.id,
            external_id=place_data["external_id"],
            name=place_data["name"],
            description=place_data.get("description"),
        )
        db.add(place)

    await db.commit()
    await db.refresh(project)
    # Load places for response
    places_result = await db.execute(select(Place).where(Place.project_id == project.id))
    project.places = list(places_result.scalars().all())
    return project


async def get_project(db: AsyncSession, project_id: int) -> Project | None:
    """Get project by ID."""
    result = await db.execute(select(Project).where(Project.id == project_id))
    return result.scalar_one_or_none()


async def get_project_with_places(db: AsyncSession, project_id: int) -> Project | None:
    """Get project with places loaded."""
    result = await db.execute(
        select(Project)
        .where(Project.id == project_id)
        .options(selectinload(Project.places))
    )
    return result.scalar_one_or_none()


async def list_projects(
    db: AsyncSession,
    *,
    page: int = 1,
    limit: int = 10,
    completed: bool | None = None,
    name: str | None = None,
    start_date_from: date | None = None,
    start_date_to: date | None = None,
) -> tuple[Sequence[Project], int]:
    """List projects with pagination and filters.

    Returns:
        Tuple of (projects, total_count).
    """
    query = select(Project)
    count_query = select(func.count()).select_from(Project)

    # Filter by completed: projects where all places are visited (or have no places)
    if completed is not None:
        completed_subq = (
            select(Place.project_id)
            .group_by(Place.project_id)
            .having(
                func.count(Place.id) == func.sum(case((Place.visited.is_(True), 1), else_=0)),
                func.count(Place.id) > 0,
            )
        ).subquery()
        if completed:
            query = query.where(Project.id.in_(select(completed_subq.c.project_id)))
            count_query = count_query.where(Project.id.in_(select(completed_subq.c.project_id)))
        else:
            query = query.where(~Project.id.in_(select(completed_subq.c.project_id)))
            count_query = count_query.where(~Project.id.in_(select(completed_subq.c.project_id)))

    if name:
        query = query.where(Project.name.ilike(f"%{name}%"))
        count_query = count_query.where(Project.name.ilike(f"%{name}%"))

    if start_date_from is not None:
        query = query.where(Project.start_date >= start_date_from)
        count_query = count_query.where(Project.start_date >= start_date_from)

    if start_date_to is not None:
        query = query.where(Project.start_date <= start_date_to)
        count_query = count_query.where(Project.start_date <= start_date_to)

    query = query.order_by(Project.created_at.desc())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    query = query.offset((page - 1) * limit).limit(limit)
    result = await db.execute(query)
    projects = result.scalars().all()

    for p in projects:
        places_result = await db.execute(select(Place).where(Place.project_id == p.id))
        p.places = list(places_result.scalars().all())

    return projects, total


async def update_project(db: AsyncSession, project_id: int, data: ProjectUpdate) -> Project | None:
    """Update project."""
    project = await get_project_with_places(db, project_id)
    if not project:
        return None

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(project, key, value)

    await db.commit()
    await db.refresh(project)
    return project


async def delete_project(db: AsyncSession, project_id: int) -> bool:
    """Delete project. Fails if any place is marked as visited."""
    project = await get_project_with_places(db, project_id)
    if not project:
        return False

    for place in project.places:
        if place.visited:
            raise ProjectHasVisitedPlacesError(
                "Cannot delete project with visited places"
            )

    await db.delete(project)
    await db.commit()
    return True


# --- Place ---


async def get_place(db: AsyncSession, project_id: int, place_id: int) -> Place | None:
    """Get place by ID within a project."""
    result = await db.execute(
        select(Place).where(Place.project_id == project_id, Place.id == place_id)
    )
    return result.scalar_one_or_none()


async def add_place_to_project(
    db: AsyncSession,
    project_id: int,
    external_id: str,
) -> Place:
    """Add place to project. Validates against Artic API and enforces limits."""
    artic = get_artic_client()

    project = await get_project_with_places(db, project_id)
    if not project:
        raise ProjectNotFoundError("Project not found")

    if len(project.places) >= MAX_PLACES:
        raise ProjectPlacesLimitError(f"Maximum {MAX_PLACES} places per project")

    for p in project.places:
        if p.external_id == external_id:
            raise DuplicatePlaceError("Place with this external_id already exists in project")

    artwork = await artic.get_artwork(external_id)
    place_data = artwork.to_place_data()

    place = Place(
        project_id=project_id,
        external_id=place_data["external_id"],
        name=place_data["name"],
        description=place_data.get("description"),
    )
    db.add(place)
    await db.commit()
    await db.refresh(place)
    return place


async def update_place(
    db: AsyncSession,
    project_id: int,
    place_id: int,
    data: PlaceUpdate,
) -> Place | None:
    """Update place (notes, visited status)."""
    place = await get_place(db, project_id, place_id)
    if not place:
        return None

    update_data = data.model_dump(exclude_unset=True)
    if "visited" in update_data and update_data["visited"]:
        update_data["visited_at"] = datetime.now()
    elif "visited" in update_data and not update_data["visited"]:
        update_data["visited_at"] = None

    for key, value in update_data.items():
        if hasattr(place, key):
            setattr(place, key, value)

    await db.commit()
    await db.refresh(place)
    return place


async def list_places(
    db: AsyncSession,
    project_id: int,
    *,
    page: int = 1,
    limit: int = 10,
    visited: bool | None = None,
    name: str | None = None,
) -> tuple[Sequence[Place], int]:
    """List places in a project with pagination and filters.

    Returns:
        Tuple of (places, total_count).
    """
    base = select(Place).where(Place.project_id == project_id)
    count_base = select(func.count()).select_from(Place).where(Place.project_id == project_id)

    if visited is not None:
        base = base.where(Place.visited == visited)
        count_base = count_base.where(Place.visited == visited)

    if name:
        base = base.where(Place.name.ilike(f"%{name}%"))
        count_base = count_base.where(Place.name.ilike(f"%{name}%"))

    total_result = await db.execute(count_base)
    total = total_result.scalar() or 0

    base = base.order_by(Place.id).offset((page - 1) * limit).limit(limit)
    result = await db.execute(base)
    return result.scalars().all(), total

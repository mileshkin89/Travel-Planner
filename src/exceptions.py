"""Application exception classes."""


class AppError(Exception):
    """Base exception for all application errors."""

    pass


class ArticApiError(AppError):
    """Error when calling the Art Institute of Chicago API."""

    pass


class ArtworkNotFoundError(ArticApiError):
    """Artwork not found in the API."""

    pass


class ProjectNotFoundError(AppError):
    """Project not found."""

    pass


class PlaceNotFoundError(AppError):
    """Place not found in the project."""

    pass


class ProjectHasVisitedPlacesError(AppError):
    """Cannot delete a project that has visited places."""

    pass


class ProjectPlacesLimitError(AppError):
    """Project places limit exceeded."""

    pass


class DuplicatePlaceError(AppError):
    """Place with this external_id already exists in the project."""

    pass

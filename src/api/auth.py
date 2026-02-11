"""Authentication API: user registration and current user info."""

from fastapi import APIRouter, Depends, HTTPException, status

from sqlalchemy import select

from src.auth import get_current_user, hash_password
from src.database.db import get_db_depends
from src.database.models import User
from src.schemas import UserCreate, UserResponse

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201,
    summary="Register user",
    description="Create a new user account. After registration, use HTTP Basic Auth with the same username and password to access protected endpoints.",
    response_description="The created user (password is not returned).",
    responses={
        400: {"description": "Bad request – username already taken"},
        201: {"description": "User successfully created"},
    },
)
async def register(
    data: UserCreate,
    db=Depends(get_db_depends),
):
    """Create a new user. Use the same credentials with HTTP Basic Auth for subsequent requests."""
    result = await db.execute(select(User).where(User.username == data.username))
    if result.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken",
        )
    user = User(
        username=data.username,
        hashed_password=hash_password(data.password),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return UserResponse.model_validate(user)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user",
    description="Return the authenticated user's profile. Requires HTTP Basic Auth.",
    response_description="The authenticated user's id, username, and created_at.",
    responses={
        200: {"description": "Current user data"},
        401: {"description": "Invalid or missing credentials – invalid username or password"},
    },
)
async def me(user: User = Depends(get_current_user)):
    """Return the current authenticated user (validates HTTP Basic credentials)."""
    return UserResponse.model_validate(user)


@router.get(
    "/example/protected",
    summary="Example protected route",
    response_description="Current user info (demonstrates auth)",
    responses={401: {"description": "Invalid or missing credentials"}},
)
async def example_protected_route(user: User = Depends(get_current_user)):
    """Example endpoint that requires HTTP Basic Auth. Returns the authenticated user's username."""
    return {"message": "Access granted", "username": user.username}

from contextlib import asynccontextmanager

from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="Travel Planner API",
    lifespan=lifespan,
)


@app.get(
    "/",
    tags=["root"],

)
async def read_root():
    """Health check endpoint to verify API availability."""
    return {"message": "Travel Planner API is running"}

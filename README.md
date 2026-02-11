# Travel Planner API

REST API for managing travel projects and places. Create projects, add artworks from the [Art Institute of Chicago](https://www.artic.edu/) as places, track notes and visited status.

**Python engineer test assessment — Travel Planner.**

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [API Overview](#api-overview)
- [Project Structure](#project-structure)
- [Development](#development)
- [License](#license)

---

## Features

- **Authentication** — User registration and HTTP Basic Auth for protected endpoints
- **Projects** — CRUD for travel projects (name, description, start date)
- **Places** — Add artworks from Art Institute of Chicago API to projects; up to 10 places per project
- **Place metadata** — Notes and visited status with optional `visited_at` timestamp
- **External API** — Search and fetch artwork details from Art Institute of Chicago API
- **Pagination & filtering** — List projects and places with filters (completed, name, date range, visited, etc.)
- **Completion** — Project is marked completed when all its places are visited

---

## Tech Stack

| Layer        | Technology                    |
|-------------|-------------------------------|
| Runtime     | Python 3.11+                  |
| Web framework | FastAPI                     |
| ASGI server | Uvicorn                       |
| ORM         | SQLAlchemy 2 (async)         |
| Database    | PostgreSQL 17                 |
| Migrations  | Alembic                       |
| Auth        | HTTP Basic Auth, Argon2 hashing |
| External API | Art Institute of Chicago API (httpx) |

---

## Prerequisites

- **Python 3.11+**
- **PostgreSQL 17** (for local setup)
- **Docker & Docker Compose** (optional, for containerized run)

---

## Installation

### Option 1: Local setup (without Docker)

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Travel-Planner
   ```

2. **Create a virtual environment and install dependencies**

   With [uv](https://github.com/astral-sh/uv) (recommended):
   ```bash
   uv venv
   uv pip install -e .
   ```

   Or with pip:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS/Linux:
   source .venv/bin/activate
   pip install -e .
   ```

3. **Configure environment** — Copy the sample env and set `POSTGRES_HOST=localhost` for local DB:
   ```bash
   copy .env.sampe .env
   ```
   (macOS/Linux: `cp .env.sampe .env`)

4. **Start PostgreSQL** and ensure database `travel_planner` exists.

5. **Run migrations**
   ```bash
   alembic upgrade head
   ```
   From project root; set `PYTHONPATH=src` if needed (e.g. `set PYTHONPATH=src` on Windows, `export PYTHONPATH=src` on macOS/Linux).

6. **Start the app**
   ```bash
   uvicorn src.app:app --reload --host 0.0.0.0 --port 8000
   ```

   API: **http://localhost:8000** · Docs: **http://localhost:8000/docs**

### Option 2: Docker Compose

1. **Clone and enter the project**
   ```bash
   git clone <repository-url>
   cd Travel-Planner
   ```

2. **Create `.env`** from sample (defaults work with Compose; `POSTGRES_HOST=db`):
   ```bash
   copy .env.sampe .env
   ```
   (macOS/Linux: `cp .env.sampe .env`)

3. **Start services**
   ```bash
   docker compose up --build
   ```
   Starts PostgreSQL (port 5432) and the API (port 8000).

4. **Run migrations manually**
   ```bash
   docker compose run web uv run alembic upgrade head
   ```

5. **Open** http://localhost:8000 and http://localhost:8000/docs

### Verify installation

- **Health:** `GET http://localhost:8000/` → `{"message": "Travel Planner API is running"}`

---

## Configuration

Environment variables (`.env`):

| Variable | Required | Description |
|----------|----------|-------------|
| `POSTGRES_DB` | Yes | Database name |
| `POSTGRES_DB_PORT` | Yes | PostgreSQL port (e.g. 5432) |
| `POSTGRES_USER` | Yes | DB user |
| `POSTGRES_PASSWORD` | Yes | DB password |
| `POSTGRES_HOST` | Yes | DB host (`localhost` locally, `db` in Docker) |
| `ARTIC_API_BASE_URL` | No | Art Institute API base URL (default: `https://api.artic.edu/api/v1`) |
| `ARTIC_API_FIELDS` | No | Comma-separated fields for artwork requests |
| `ARTIC_USER_AGENT` | No | User-Agent for Art Institute API requests |

---

## Running the Application

- **Local:** `uvicorn src.app:app --reload --host 0.0.0.0 --port 8000`
- **Docker:** `docker compose up --build`

Interactive API docs: **http://localhost:8000/docs** (Swagger UI).  
OpenAPI schema: **http://localhost:8000/openapi.json** (when the app is running), or see [openapi.json](openapi.json) in the repository.

---

## API Overview

Base path: `/api`. All endpoints except health and auth register require **HTTP Basic Auth** (username/password from registration).

| Method | Endpoint | Description |
|--------|----------|-------------|
| **Health** | | |
| GET | `/` | Health check |
| **Auth** | | |
| POST | `/api/auth/register` | Register user |
| GET | `/api/auth/me` | Current user (Basic Auth) |
| GET | `/api/auth/example/protected` | Example protected route |
| **Projects** | | |
| POST | `/api/projects` | Create project (optional initial places) |
| GET | `/api/projects` | List projects (paginated, filter: completed, name, start_date) |
| GET | `/api/projects/{id}` | Get project with places |
| PUT | `/api/projects/{id}` | Update project |
| DELETE | `/api/projects/{id}` | Delete project (fails if any place is visited) |
| **Places (in projects)** | | |
| POST | `/api/projects/{project_id}/places` | Add place by Art Institute `external_id` |
| GET | `/api/projects/{project_id}/places` | List places (paginated, filter: visited, name) |
| GET | `/api/projects/{project_id}/places/{place_id}` | Get place |
| PATCH | `/api/projects/{project_id}/places/{place_id}` | Update notes / visited |
| **Places (External API)** | | |
| GET | `/api/places/search?q=...` | Search Art Institute artworks |
| GET | `/api/places/{artwork_id}` | Get artwork by ID from Art Institute API |

- Projects: max 10 places per project; no duplicate `external_id` per project.
- Project `completed` is `true` when all places are visited.
- Deleting a project is allowed only when it has no visited places.

---

## Project Structure

```
Travel-Planner/
├── src/
│   ├── app.py              # FastAPI app, router registration
│   ├── auth.py             # HTTP Basic Auth, password hashing
│   ├── settings.py         # Pydantic settings from .env
│   ├── schemas.py          # Pydantic request/response models
│   ├── exceptions.py       # Custom exceptions (e.g. ArtworkNotFoundError)
│   ├── api/
│   │   ├── auth.py         # Register, /me, example protected
│   │   ├── projects.py     # Project CRUD
│   │   ├── places.py       # Place CRUD within projects
│   │   └── places_external.py  # Search & get from Art Institute API
│   ├── database/
│   │   ├── db.py           # Async engine, session, get_db_depends
│   │   ├── models.py       # User, Project, Place (SQLAlchemy)
│   │   └── migrations/     # Alembic migrations
│   └── services/
│       ├── artic_api.py    # Art Institute of Chicago API client
│       └── project_service.py  # Project/place business logic
├── alembic.ini
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
├── uv.lock
└── .env.sampe              # Sample env (copy to .env)
```

---

## Development

- **Code style:** Follow project conventions; consider `ruff` or `black` if configured.
- **Migrations:** After changing `src/database/models.py`, create a new revision:
  ```bash
  alembic revision --autogenerate -m "description"
  alembic upgrade head
  ```
- **Tests:** Add tests under `tests/` if present; run with `pytest` (or project test command).

---

## License

See [LICENSE](LICENSE) in the repository.

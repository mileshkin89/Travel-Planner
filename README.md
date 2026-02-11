# Travel-Planner

Python engineer test assessment - Travel Planner

## Installation

### Prerequisites

- **Python 3.11+**
- **Docker and Docker Compose** (optional, for running with containers)
- **PostgreSQL 17** (when running locally)

### Option 1: Local setup (without Docker)

1. **Clone the repository** (if not already done):
   ```bash
   git clone <repository-url>
   cd Travel-Planner
   ```

2. **Create a virtual environment and install dependencies**  
   Using [uv](https://github.com/astral-sh/uv) (recommended):
   ```bash
   uv venv
   uv pip install -e .
   ```
   Or with pip:
   ```bash
   python -m venv .venv
   # On Windows:
   .venv\Scripts\activate
   # On macOS/Linux:
   source .venv/bin/activate
   pip install -e .
   ```

3. **Configure environment variables**  
   Copy the sample env file and adjust values if needed:
   ```bash
   copy .env.sampe .env
   ```
   (On macOS/Linux: `cp .env.sampe .env`)

   Ensure `.env` contains your PostgreSQL settings, for example:
   ```
   POSTGRES_DB=travel_planner
   POSTGRES_DB_PORT=5432
   POSTGRES_USER=admin
   POSTGRES_PASSWORD=password123
   POSTGRES_HOST=localhost
   ```
   Use `POSTGRES_HOST=localhost` when the database runs on your machine.

4. **Start PostgreSQL**  
   Run a local PostgreSQL 17 instance (e.g. via Docker or a system install) and create the `travel_planner` database if it does not exist.

5. **Run database migrations** (when applicable):
   ```bash
   alembic upgrade head
   ```
   Run this from the project root; ensure `PYTHONPATH` includes `src` if needed (e.g. `set PYTHONPATH=src` on Windows or `export PYTHONPATH=src` on macOS/Linux).

6. **Start the application**:
   ```bash
   uvicorn src.app:app --reload --host 0.0.0.0 --port 8000
   ```
   With `PYTHONPATH=src` (if required):
   ```bash
   # Windows (PowerShell)
   $env:PYTHONPATH="src"; uvicorn app:app --reload --host 0.0.0.0 --port 8000

   # macOS/Linux
   PYTHONPATH=src uvicorn app:app --reload --host 0.0.0.0 --port 8000
   ```

   The API will be available at **http://localhost:8000**. Open http://localhost:8000/docs for the interactive Swagger UI.

### Option 2: Docker Compose

1. **Clone the repository** and go to the project directory:
   ```bash
   git clone <repository-url>
   cd Travel-Planner
   ```

2. **Create the `.env` file** from the sample:
   ```bash
   copy .env.sampe .env
   ```
   (On macOS/Linux: `cp .env.sampe .env`.)  
   The default values work with the Compose stack; `POSTGRES_HOST=db` is used by the app service.

3. **Build and start services**:
   ```bash
   docker compose up --build
   ```

   This starts:
   - **PostgreSQL** on port `5432`
   - **Web API** (FastAPI + Uvicorn) on port `8000`

4. **Run migrations manually** (after the database is up):
   ```bash
   docker compose run web uv run alembic upgrade head
   ```

5. Open **http://localhost:8000** for the API and **http://localhost:8000/docs** for the Swagger UI.

### Verify installation

- **Health check:** `GET http://localhost:8000/` should return: `{"message": "Travel Planner API is running"}`.

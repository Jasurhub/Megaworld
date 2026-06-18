# EdTech Backend

Production-grade adaptive learning platform backend built with FastAPI, SQLModel, PostgreSQL, Redis, and ARQ.

## Features

- **Dynamic Difficulty Engine** – Real-time question difficulty recalculation via Redis + ARQ workers
- **Auto-Test Generator** – 3-tier topic-based question selection algorithm
- **Role-Based Access** – Admin / Teacher / Student with JWT refresh rotation
- **Async-First** – asyncpg, async Redis, fully non-blocking

## Quick Start

```bash
# Install Poetry (if not already installed)
curl -sSL https://install.python-poetry.org | python3 -
# Or install via pip: pip install poetry

# Ensure Poetry is in your PATH
export PATH="$HOME/.local/bin:$PATH"

# Install project dependencies (including dev dependencies)
poetry install --with dev

# Copy environment variables and adjust as needed
cp .env.example .env

# Start required services (PostgreSQL, Redis) via Docker
docker-compose up -d

# Apply database migrations
poetry run alembic upgrade head

# Run the development server
poetry run uvicorn app.main:app --reload
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Framework | FastAPI 0.115+ |
| ORM | SQLModel 0.0.22+ (SQLAlchemy 2.0) |
| Database | PostgreSQL 15+ (asyncpg) |
| Cache/Queue | Redis 7+ |
| Task Workers | ARQ 0.26+ |
| Auth | python-jose + passlib/bcrypt |
| Validation | Pydantic v2 (strict mode) |
| Migrations | Alembic 1.13+ (async) |
| Logging | structlog (JSON) |
| Linting | Ruff + mypy (strict) |

## Project Structure

```
app/
├── core/        # config, database, security, logging, exceptions
├── api/      # routers, deps, middleware
├── models/      # SQLModel tables with soft-delete mixin
├── schemas/     # Pydantic v2 DTOs
├── services/    # business logic (question_selector, difficulty, grading)
├── workers/     # ARQ background tasks
└── main.py      # app factory, lifespan, router mounting
```

## Environment Variables

See `.env.example` for all required configuration values.

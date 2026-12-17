# Development Guide

## Prerequisites

- **Python 3.11**
- **Node.js 20+**
- **PostgreSQL 16** (or Docker)
- **Tesseract OCR** (optional, required only for scanned image-only PDFs)

## Local Setup

### 1. Start PostgreSQL

```bash
docker compose up -d db
```

### 2. Backend

```bash
cd backend
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate

pip install -r requirements-dev.txt
cp .env.example .env   # Set JWT_SECRET_KEY and DATABASE_URL
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend

```bash
cd frontend
cp .env.example .env
npm ci
npm run dev
```

Or use the root `Makefile` targets (`make setup`, `make db-up`, `make migrate`, `make backend`, `make frontend`, `make test`, `make lint`).

## Environment Variables

### Backend (`backend/.env`)

| Variable | Description |
| :-- | :-- |
| `DATABASE_URL` | PostgreSQL SQLAlchemy URL (`postgresql+psycopg://user:pass@host:5432/db`) |
| `JWT_SECRET_KEY` | Signing secret for JWTs (`openssl rand -hex 32`) |
| `JWT_ALGORITHM` | Defaults to `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token TTL (default `30`) |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token TTL (default `7`) |
| `FRONTEND_ORIGIN` | Allowed CORS origin (default `http://localhost:5173`) |
| `UPLOAD_DIR` | Directory for uploaded statements (default `./uploads`) |
| `TESSERACT_PATH` | Optional path to Tesseract binary |

### Frontend (`frontend/.env`)

| Variable | Description |
| :-- | :-- |
| `VITE_API_URL` | Backend API base URL (default `http://localhost:8000/api/v1`) |

## Running Tests & Linters

```bash
# Backend
cd backend
ruff check .
pytest tests/ -v

# Frontend
cd frontend
npm run lint
npm test -- --run
npm run build
```

## Troubleshooting

- **Scanned PDF fails with `OCR_MISSING`**: Install Tesseract OCR (`tesseract-ocr` on Linux, or set `TESSERACT_PATH` on Windows).
- **`Database configuration is missing` on startup**: Ensure `backend/.env` defines `DATABASE_URL` (or `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASS`, `DB_NAME`).

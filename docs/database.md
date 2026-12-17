# Database

InsightBank AI uses **PostgreSQL 16** in production and **Alembic** as the schema source of truth.

## Tables & Relationships

| Table | Purpose | Key Relationships |
| :-- | :-- | :-- |
| `users` | User accounts, hashed passwords, profile fields | One-to-many with `statements` |
| `revoked_tokens` | JTI blacklist for logged-out/rotated refresh tokens | Independent lookup by `jti` |
| `categories` | 12 default transaction categories with keyword lists, colors, icons | Seeded via `app.seed` |
| `statements` | Uploaded statement metadata, processing status (`PENDING`, `PROCESSING`, `SUCCESS`, `FAILED`), totals | Belongs to `users`; one-to-many with `transactions` and `insights` (cascade delete) |
| `transactions` | Parsed debit/credit entries, balance, category, merchant | Belongs to `statements` |
| `insights` | Generated insight cards (`type`, `title`, `body`, `severity`) | Belongs to `statements` |

See [schema.sql](database/schema.sql) for the reference PostgreSQL DDL.

## Migrations (Alembic)

Migrations live in `backend/alembic/versions/` (baseline: `20260503_0001_postgresql_baseline.py`).

```bash
cd backend
alembic upgrade head
```

`Base.metadata.create_all()` is only executed at import time when `TESTING` is set (for isolated unit tests). Always use Alembic for PostgreSQL schema updates.

## Category Seeding

Default categories are defined in a single place: `backend/app/seed.py` (`DEFAULT_CATEGORIES`).
The FastAPI lifespan hook seeds missing categories on startup, and you can also run the CLI manually:

```bash
cd backend
python -m app.seed
```

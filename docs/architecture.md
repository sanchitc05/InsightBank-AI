# Architecture

This document explains how InsightBank AI is put together: the components, how a statement travels through the system, the data model, and the key design decisions.

## 1. System overview

```mermaid
flowchart LR
    U[User] --> FE[React SPA<br/>Vite · React Query · Recharts]
    FE -- "HTTP/JSON · JWT" --> API[FastAPI backend]
    API --> DB[(PostgreSQL)]
    API --> FS[(Upload directory)]
    API --> OCR[Tesseract OCR<br/>scanned PDFs only]
```

| Component | Responsibility |
| :-- | :-- |
| **Frontend** (`frontend/`) | Authentication, statement upload, dashboards, transaction table, insights, statement comparison |
| **Backend** (`backend/app/`) | REST API, statement ingestion pipeline, analytics, insight generation |
| **PostgreSQL** | Users, statements, transactions, categories, insights, revoked tokens |
| **Upload directory** | Temporary storage of uploaded PDF/CSV files (`UPLOAD_DIR`, git-ignored) |
| **Tesseract** | Optional OCR engine, used only when a PDF has no extractable text |

## 2. Backend layers

The backend follows a straightforward layered design. Each layer only depends on the ones below it.

```
routers/    HTTP concerns: request validation, auth, response models
   ↓
services/   Business logic: ingestion pipeline, analytics queries
   ↓
parsers/ analytics/    Domain logic: bank parsers, OCR, categorizer, insights engine
   ↓
models/ + database.py  Persistence: SQLAlchemy models, engine, sessions
```

| Package | Contents |
| :-- | :-- |
| `core/` | `security.py` (JWT + bcrypt helpers), `dependencies.py` (`get_current_user`), `rate_limit.py` (SlowAPI limiter) |
| `models/` | `User`, `Statement`, `Transaction`, `Category`, `Insight`, `RevokedToken` |
| `schemas/` | Pydantic request/response models |
| `routers/` | `auth`, `statements`, `transactions`, `analytics`, `insights` |
| `services/` | `ingestion_service.py` (the processing pipeline), `analytics_service.py` (summaries, trends, comparisons) |
| `parsers/` | `parser_factory.py` (bank detection), `base_parser.py`, `sbi_parser.py`, `hdfc_parser.py`, `icici_parser.py`, `csv_parser.py`, `ocr_extractor.py` |
| `analytics/` | `categorizer.py`, `insights_engine.py`, `trend_analyzer.py` |
| top level | `main.py` (app, middleware, exception handlers), `database.py`, `exceptions.py`, `api_version.py` |

## 3. Statement ingestion flow

This is the core of the product. Uploading is fast and non-blocking: the request returns immediately and the heavy work runs in a background task with its own database session.

```mermaid
sequenceDiagram
    participant UI as React UI
    participant API as POST /statements/upload
    participant BG as Background task
    participant DB as PostgreSQL

    UI->>API: PDF or CSV file (JWT)
    API->>API: validate extension, save as UUID file
    API->>API: detect bank (quick text sniff)
    API->>DB: insert Statement (status = PENDING)
    API-->>UI: statement_id, status, bank_name
    API->>BG: process_bank_statement(id, path)
    BG->>DB: status = PROCESSING
    BG->>BG: is the PDF scanned? → run Tesseract OCR
    BG->>BG: select parser (SBI / HDFC / ICICI / CSV)
    BG->>BG: parse → DataFrame of transactions
    BG->>BG: extract account number + statement period
    BG->>DB: duplicate check (account, month, year, user)
    BG->>BG: categorize + extract merchant per row
    BG->>DB: insert transactions, totals, status = SUCCESS
    UI->>API: poll GET /statements/{id}
    API-->>UI: status SUCCESS / FAILED (+ error_log)
```

Key behaviors:

- **Bank detection** (`parser_factory.detect_bank`): CSV files are identified by extension. For PDFs, the first pages are scanned for bank names (e.g. "STATE BANK OF INDIA", "HDFC BANK", "ICICI BANK") and mapped to a parser. Unknown banks fall back to the generic parser.
- **OCR**: `OCRExtractor.is_likely_scanned` decides whether the PDF has a text layer. If not, pages are rendered with `pypdfium2` and read with Tesseract. If Tesseract is missing, the statement fails with a clear `OCR_MISSING` error rather than silently producing nothing.
- **CPU-bound work** (OCR, parsing, bank detection) runs through `asyncio.to_thread` so the event loop stays responsive.
- **Duplicate protection**: a statement with the same `(account_number, month, year, user_id)` as an existing non-failed one is rejected and marked `FAILED` with an explanatory message. A database unique constraint backs this up.
- **Failure handling**: parser problems are raised as `StatementParsingException` (parser name, line, context, error code) and returned as structured 422 responses. On server start, any statement stuck in `PROCESSING` is reset to `FAILED` ("interrupted by server restart").

### Adding a new bank parser

1. Create `parsers/<bank>_parser.py` subclassing `BaseParser` and implement `parse_table` and/or `parse_text`.
2. Add the bank's name keywords to `BANK_KEYWORDS` and the class to `PARSER_MAP` in `parser_factory.py`.
3. Add fixtures and a `tests/test_<bank>_parser.py`.

(Details in [parser-guide.md](parser-guide.md).)

## 4. Categorization and analytics

**Categorizer** (`analytics/categorizer.py`): loads categories from the database. Each category has a JSON list of keywords. A transaction description is lower-cased and the first category with a matching keyword wins; otherwise it is `Uncategorized`. `extract_merchant` strips payment-rail prefixes (UPI, IMPS, NEFT, RTGS, POS, ATM, …), UPI IDs, long reference numbers and IFSC codes.

**Analytics service** (`services/analytics_service.py`): builds period summaries (income, expenses, net, category breakdown), monthly trend series, and two-statement comparisons. Most endpoints accept either a specific statement or a `YYYY-MM` month filter that spans statements.

**Insights engine** (`analytics/insights_engine.py`): runs on a pandas DataFrame of a statement's transactions. Each rule is isolated in its own `try/except`, so one failing rule never blocks the others.

| Rule | Logic |
| :-- | :-- |
| Anomaly detection | Flags debits above `mean + 2.5 × standard deviation` |
| Top merchants | Highest-spend merchants for the period |
| Savings rate | Ratio of net savings to income, with a tip based on the value |
| Category budget warning | Warns when a category takes an unusually large share of spend |
| Peak spend day | Day (or weekday) with the highest spending |

`analytics/trend_analyzer.detect_recurring` finds recurring payments across statements. Insights are stored in the `insights` table with a type (`anomaly`, `pattern`, `tip`) and severity (`info`, `warn`, `alert`). Regenerating insights replaces the previous set for that statement. The endpoint is rate-limited to 1 request/minute.

> The insights are rule-based and statistical, not LLM-generated. A natural-language summary layer is on the [roadmap](../README.md#-roadmap).

## 5. Data model

```mermaid
erDiagram
    USERS ||--o{ STATEMENTS : owns
    STATEMENTS ||--o{ TRANSACTIONS : contains
    STATEMENTS ||--o{ INSIGHTS : has
    CATEGORIES }o..o{ TRANSACTIONS : "matched by keyword"

    USERS {
        int id PK
        string email UK
        string hashed_password
        string full_name
        string currency
    }
    STATEMENTS {
        int id PK
        int user_id FK
        string bank_name
        string account_number
        int month
        int year
        numeric total_credit
        numeric total_debit
        string status "PENDING|PROCESSING|SUCCESS|FAILED"
        string error_log
    }
    TRANSACTIONS {
        int id PK
        int statement_id FK
        date txn_date
        text description
        numeric debit
        numeric credit
        numeric balance
        string category
        string merchant
    }
    INSIGHTS {
        int id PK
        int statement_id FK
        string type "anomaly|pattern|tip"
        string severity "info|warn|alert"
        string title
        text body
    }
    CATEGORIES {
        int id PK
        string name
        json keywords
        string color
        string icon
    }
    REVOKED_TOKENS {
        int id PK
        string jti UK
    }
```

- Deleting a user or statement cascades to its dependent rows.
- `statements` has a unique constraint on `(account_number, month, year, user_id)`.
- `transactions` is indexed on `txn_date`, `category` and `statement_id`.
- `transactions.category` stores the category *name*, not a foreign key, so renaming or deleting a category never breaks historical data.
- **Alembic is the source of truth** for the schema (`backend/alembic/versions/`). `docs/database/schema.sql` is a human-readable reference only.

## 6. Authentication and security

- **Passwords** are hashed with bcrypt.
- **Tokens**: short-lived access tokens (default 30 min) and longer refresh tokens (default 7 days), both JWTs carrying a unique `jti` and a `type` claim.
- **Revocation**: logout and refresh store the token's `jti` in `revoked_tokens`; revoked tokens are rejected.
- **Authorization**: every statement, transaction and insight query is filtered by the current user's id, so users can only see their own data.
- **Rate limiting** (SlowAPI): e.g. 5/min on registration and 1/min on insight generation. Disabled when `TESTING=true`.
- **CORS** is restricted to `FRONTEND_ORIGIN` (plus local dev ports).
- **Uploads** are limited to `.pdf` and `.csv` and stored under random UUID filenames.
- `JWT_SECRET_KEY` **must** be set via environment in any real deployment.

## 7. Frontend architecture

```
src/
├── main.jsx            # React root, QueryClientProvider
├── App.jsx             # providers, lazy-loaded routes, layout
├── pages/              # Dashboard, UploadPage, TransactionsPage, Insights, Compare, Settings, auth/Login, auth/Register, NotFound
├── components/         # UploadCard, StatementList, TransactionTable, InsightCard, MonthPicker, Navbar, Sidebar, Toast, ErrorBoundary, ProtectedRoute, …
├── charts/             # CategoryPie, IncomeExpenseBar, BalanceLine, SpendHeatmap
├── hooks/              # useStatements, useTransactions, useAnalytics, useInsights, useCategoryMeta, useDebounce, useToast
├── context/            # AuthContext, ToastContext
├── services/api.js     # Axios client, token handling, endpoint functions
├── lib/queryClient.js  # React Query defaults
└── utils/format.js     # currency/date formatting
```

Design choices:

- **Server state with TanStack Query**: caching, request deduplication, background refetching and automatic retries replace hand-written loading/error state. Query keys are namespaced (`['statements']`, `['analytics', 'summary', id]`, `['transactions', params]`, `['insights', id]`).
- **Request cancellation**: API functions accept an `AbortSignal`, so stale requests don't overwrite newer results.
- **Route protection**: `ProtectedRoute` guards all private pages; `AuthContext` holds the user and token lifecycle.
- **Resilience**: a global `ErrorBoundary` prevents white-screen crashes, and `ToastContext` de-duplicates and caps notifications.
- **Code splitting**: every page is lazy-loaded behind `Suspense`.

## 8. Testing strategy

| Layer | Tooling | What is covered |
| :-- | :-- | :-- |
| Backend unit/integration | pytest + FastAPI `TestClient`, in-memory SQLite | Auth, API, DB config, SBI/HDFC/ICICI parsers, ingestion, insights, OCR integration |
| Frontend | Vitest + React Testing Library (jsdom) | App shell, Dashboard, UploadCard, ErrorBanner |
| CI | GitHub Actions | Ruff, pytest with coverage gate, ESLint, Vitest with coverage thresholds, production build |

## 9. Key design decisions

| Decision | Rationale |
| :-- | :-- |
| **PostgreSQL only** (migrated from MySQL) | Better constraint support and a single production target; SQLite is allowed only for tests. See [decisions/postgresql-migration.md](decisions/postgresql-migration.md). |
| **Background ingestion** | OCR and parsing can take many seconds; the API stays responsive and the UI shows live status. |
| **Bank-specific parser classes behind a factory** | Statement layouts differ widely; isolating them keeps each parser small and testable. |
| **Rule-based insights** | Deterministic, explainable, fast, and free to run locally, which suits private financial data. |
| **Alembic migrations over `create_all`** | Reproducible, reviewable schema changes. |
| **Local-first processing** | Financial data never leaves the user's machine or database. |

## 10. Known limitations

- Axis and Kotak statements are detected but parsed with the HDFC layout, so accuracy is not guaranteed.
- Background tasks run in-process (FastAPI `BackgroundTasks`); a task queue (Celery/RQ/Arq) would be the next step for scale.
- Categorization is first-match keyword matching with no user-defined rules yet.
- Insights are statistical; there is no ML model or LLM in the loop yet.
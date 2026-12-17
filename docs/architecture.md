# Architecture

InsightBank AI is a full-stack personal finance analyzer built with **FastAPI**, **PostgreSQL**, and **React (Vite + TanStack Query)**.

## System Overview

```text
┌───────────────────────────┐       HTTP / JSON (Cookies)       ┌──────────────────────────────┐
│     React 19 SPA          │ ────────────────────────────────▶ │       FastAPI Backend        │
│  (Vite + Tailwind +       │                                   │  /api/v1/*                   │
│   TanStack Query)         │ ◀──────────────────────────────── │                              │
└───────────────────────────┘                                   └──────────────┬───────────────┘
                                                                               │
                              ┌────────────────────────┬───────────────────────┼──────────────────────┐
                              ▼                        ▼                       ▼                      ▼
                        app/routers/             app/services/           app/parsers/           app/analytics/
                   (auth, statements,         (ingestion_service,      (SBI, HDFC, ICICI,      (categorizer,
                    transactions,              analytics_service)       CSV, OCR fallback)      insights_engine,
                    analytics, insights)                                                        trend_analyzer)
                                                       │
                                                       ▼
                                              ┌────────────────┐
                                              │ PostgreSQL 16  │
                                              │ (SQLAlchemy +  │
                                              │  Alembic)      │
                                              └────────────────┘
```

## Statement Ingestion Data Flow

```text
PDF / CSV Upload
  └─▶ POST /api/v1/statements/upload
        ├─ Save file with UUID name in UPLOAD_DIR
        ├─ Detect bank synchronously (parser_factory.detect_bank)
        ├─ Insert Statement row with status = PENDING
        └─ Enqueue background task: IngestionService.process_statement_task
              ├─ 1. Update status = PROCESSING
              ├─ 2. Check if PDF is scanned (OCRExtractor.is_likely_scanned)
              ├─ 3. Run Tesseract OCR if scanned (OCRExtractor.extract_from_pdf)
              ├─ 4. Select parser (parser_factory.get_parser) & parse into DataFrame
              ├─ 5. Categorize & extract merchant (Categorizer)
              ├─ 6. Store Transaction rows + update Statement totals & status = SUCCESS
              └─ 7. On failure: record error_log & mark status = FAILED
```

Once stored, analytics and insights are served from PostgreSQL:

- **Analytics** (`app/services/analytics_service.py`): computes income/expense summaries, category breakdowns, month-over-month trends, and statement comparisons.
- **Insights** (`app/analytics/insights_engine.py`, `app/analytics/trend_analyzer.py`): detects spending anomalies, top merchants, savings rate, category budget warnings, peak spend days, and recurring payments.

## Module Map

### Backend (`backend/app/`)

| Module | Responsibility |
| :-- | :-- |
| `main.py` | FastAPI app initialization, lifespan hooks, CORS, rate-limit and error handlers, router registration |
| `database.py` | SQLAlchemy engine, `SessionLocal`, `Base`, `get_db`, PostgreSQL URL builder |
| `seed.py` | Single source of truth for the 12 default transaction categories (`python -m app.seed`) |
| `core/` | JWT/password helpers (`security.py`), auth dependency (`dependencies.py`), SlowAPI limiter (`rate_limit.py`) |
| `models/` | ORM models: `User`, `RevokedToken`, `Statement`, `Transaction`, `Category`, `Insight` |
| `schemas/` | Pydantic request/response models |
| `routers/` | HTTP endpoints: `auth.py`, `statements.py`, `transactions.py`, `analytics.py`, `insights.py` |
| `services/` | `ingestion_service.py` (background PDF/CSV pipeline) and `analytics_service.py` |
| `parsers/` | `BaseParser`, `SBIParser`, `HDFCParser`, `ICICIParser`, `CSVParser`, `OCRExtractor`, `parser_factory` |
| `analytics/` | `Categorizer`, `InsightsEngine`, `trend_analyzer` |

### Frontend (`frontend/src/`)

| Directory | Responsibility |
| :-- | :-- |
| `pages/` | Route screens: `Dashboard`, `UploadPage`, `TransactionsPage`, `Insights`, `Compare`, `Settings`, `Login`, `Register`, `NotFound` |
| `components/` | Reusable UI: `Navbar`, `UploadCard`, `TransactionTable`, `ErrorBoundary`, `ErrorBanner`, `ProtectedRoute`, `Skeleton` |
| `charts/` | Recharts visualizations: `CategoryPieChart`, `IncomeExpenseBarChart`, `BalanceLineChart`, `SpendHeatmap` |
| `hooks/` | TanStack Query hooks: `useStatements`, `useTransactions`, `useAnalytics`, `useInsights`, plus `useCategoryMeta`, `useDebounce`, `useToast` |
| `context/` | `AuthContext` (session/refresh state) and `ToastContext` (notification queue) |
| `services/` | Axios API client (`api.js`) with `AbortController` support and automatic token refresh |
| `lib/` | `queryClient.js` (TanStack Query client defaults) |

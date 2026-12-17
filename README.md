<div align="center">

# 🏦 InsightBank AI

**Turn raw bank statements into clear, actionable financial insight.**

Upload a PDF or CSV statement from your bank. InsightBank AI extracts every transaction, categorizes it, and shows you where your money goes through interactive dashboards and automatically generated insights.

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![CI](https://github.com/sanchitc05/InsightBank-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/sanchitc05/InsightBank-AI/actions/workflows/ci.yml)
[![Status](https://img.shields.io/badge/status-active%20development-yellow)](#roadmap)

[Features](#-features) · [Tech stack](#-tech-stack) · [Quick start](#-quick-start) · [Architecture](#-architecture) · [API](#-api-overview) · [Testing](#-testing) · [Roadmap](#-roadmap)

<img src="docs/images/dashboard.png" alt="InsightBank AI dashboard" width="100%" />

</div>

---

## 📋 Overview

Reading bank statements is tedious: long PDFs, inconsistent layouts, and no easy way to see patterns. InsightBank AI automates the whole pipeline:

1. **Upload** a statement (PDF, scanned PDF, or CSV).
2. **Detect** the bank and parse the transactions, using OCR when the PDF is a scan.
3. **Categorize** each transaction and extract a clean merchant name.
4. **Analyze** spending, income, balance trends, and month-to-month changes.
5. **Surface insights** such as unusual transactions, recurring payments, savings rate, and budget warnings.

<div align="center">
<img src="docs/images/parsing-illustration.png" alt="Statement parsing illustration" width="80%" />
</div>

---

## ✨ Features

| Area | What you get |
| :-- | :-- |
| **Multi-bank parsing** | Dedicated parsers for SBI, HDFC and ICICI statements, plus generic CSV import |
| **Scanned PDF support** | Automatic detection of image-only PDFs, with Tesseract OCR as a fallback |
| **Smart categorization** | 12 default categories (Food, Rent, Utilities, Shopping, EMI, Salary, Transport, Entertainment, Healthcare, Education, Transfer, ATM) driven by editable keyword lists |
| **Merchant extraction** | Strips UPI/IMPS/NEFT prefixes, reference numbers and IFSC codes to leave a readable merchant name |
| **Dashboard** | Category pie, income vs. expense bars, balance line, and spend heatmap |
| **Insights** | Statistical anomaly detection, top merchants, savings rate, category budget warnings, peak spend day, recurring-payment detection |
| **Statement comparison** | Compare two statements side by side |
| **Accounts & security** | JWT authentication with refresh tokens and token revocation, bcrypt password hashing, per-user data isolation, rate limiting |
| **Reliability** | Background processing with status tracking (`PENDING → PROCESSING → SUCCESS/FAILED`), duplicate-statement detection, structured parser errors |

---

## 🧰 Tech stack

| Layer | Technology |
| :-- | :-- |
| **Frontend** | React 19, Vite, React Router 7, TanStack Query, Recharts, Tailwind CSS, Axios, react-dropzone |
| **Backend** | FastAPI, SQLAlchemy 2.0, Alembic, Pydantic, SlowAPI (rate limiting), PyJWT, bcrypt |
| **Parsing & OCR** | pdfplumber, pypdfium2, Tesseract (pytesseract), Camelot, pandas |
| **Analytics** | pandas, NumPy, scikit-learn, fuzzywuzzy |
| **Database** | PostgreSQL 16 |
| **Testing & CI** | pytest, Vitest, React Testing Library, Ruff, GitHub Actions |

---

## 🚀 Quick start

### Option A: Docker (recommended)

```bash
git clone https://github.com/sanchitc05/InsightBank-AI.git
cd InsightBank-AI
cp .env.example .env      # optional: customize DB credentials and JWT_SECRET_KEY
docker compose up --build
```

| Service | URL |
| :-- | :-- |
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| Swagger docs | http://localhost:8000/docs |

### Option B: Manual setup

**Prerequisites:** Python 3.11+, Node.js 20+, PostgreSQL 16 (or Docker), and optionally [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) for scanned PDFs.

```bash
# 1. Database
docker run --name insightbank-postgres \
  -e POSTGRES_USER=insightbank -e POSTGRES_PASSWORD=password -e POSTGRES_DB=bank_analyzer \
  -p 5432:5432 -d postgres:16

# 2. Backend
cd backend
python -m venv venv && source venv/bin/activate      # Windows: .\venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env                                  # Windows: Copy-Item .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# 3. Frontend (new terminal)
cd frontend
cp .env.example .env
npm install
npm run dev
```

### Configuration

Set these in `backend/.env`:

| Variable | Purpose |
| :-- | :-- |
| `DATABASE_URL` | PostgreSQL connection string (`postgresql+psycopg://user:pass@host:5432/db`) |
| `JWT_SECRET_KEY` | **Required.** Generate one with `openssl rand -hex 32` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` / `REFRESH_TOKEN_EXPIRE_DAYS` | Token lifetimes (defaults: 30 min / 7 days) |
| `FRONTEND_ORIGIN` | Allowed CORS origin (default `http://localhost:5173`) |
| `UPLOAD_DIR` | Where uploaded statements are stored |
| `TESSERACT_PATH` | Optional path to the Tesseract executable |

Frontend: `VITE_API_URL` (default `http://localhost:8000/api/v1`).

> 🔒 **Privacy:** statements contain sensitive data. Everything runs on your own machine and database. Never commit real statements, and keep `.env` out of version control (already in `.gitignore`).

---

## 🏗️ Architecture

```
React SPA  ──HTTP/JSON──▶  FastAPI  ──▶  PostgreSQL
(Vite, React Query)        │
                           ├─ routers/    HTTP layer (auth, statements, transactions, analytics, insights)
                           ├─ services/   ingestion pipeline, analytics queries
                           ├─ parsers/    bank detection, SBI / HDFC / ICICI / CSV parsers, OCR
                           └─ analytics/  categorizer, insights engine, recurring-payment detection
```

Uploads return immediately with a `PENDING` statement; parsing runs as a background task and the UI polls for the final status. See **[docs/architecture.md](docs/architecture.md)** for the full data flow, module map and data model.

### Project structure

```
InsightBank-AI/
├── backend/
│   ├── app/
│   │   ├── core/          # auth dependencies, JWT/password helpers, rate limiter
│   │   ├── models/        # SQLAlchemy models
│   │   ├── schemas/       # Pydantic request/response schemas
│   │   ├── routers/       # API endpoints
│   │   ├── services/      # ingestion + analytics services
│   │   ├── parsers/       # bank parsers + OCR extractor
│   │   ├── analytics/     # categorizer, insights engine, trend analyzer
│   │   └── main.py        # FastAPI app entry point
│   ├── alembic/           # database migrations
│   └── tests/             # pytest suite
├── frontend/
│   └── src/
│       ├── pages/         # route-level screens
│       ├── components/    # reusable UI
│       ├── charts/        # Recharts visualizations
│       ├── hooks/         # React Query data hooks
│       ├── context/       # auth + toast providers
│       └── services/      # API client
├── docs/                  # architecture, API, database, development guides
├── .github/workflows/     # CI
└── docker-compose.yml
```

---

## 🏦 Supported banks

| Bank / format | Status |
| :-- | :-- |
| **SBI** (PDF, including scanned) | ✅ Supported |
| **HDFC** (PDF) | ✅ Supported |
| **ICICI** (PDF) | ✅ Supported |
| **Generic CSV** | ✅ Supported |
| Axis, Kotak | 🧪 Detected, parsed with the HDFC layout (experimental) |

Want to add a bank? See the [parser guide](docs/parser-guide.md).

---

## 🔌 API overview

All endpoints live under `/api/v1`. Interactive documentation is available at `/docs` (Swagger) and `/redoc`.

| Group | Endpoints |
| :-- | :-- |
| **Auth** | `POST /auth/register` · `POST /auth/login` · `POST /auth/refresh` · `POST /auth/logout` · `GET/PUT /auth/me` |
| **Statements** | `POST /statements/upload` · `GET /statements` · `GET /statements/{id}` · `DELETE /statements/{id}` |
| **Transactions** | `GET /transactions` (filter by statement, month, category, search, …) |
| **Analytics** | `GET /analytics/summary` · `/analytics/summary/{id}` · `/analytics/categories` · `/analytics/trend` · `/analytics/compare` |
| **Insights** | `GET /insights` · `GET /insights/{id}` · `POST /insights/generate/{id}` |

Full reference: [docs/api.md](docs/api.md).

---

## 🧪 Testing

```bash
# Backend
cd backend && pytest --cov=app

# Frontend
cd frontend && npm test -- --run
npm run lint && npm run build
```

Backend tests run against an in-memory SQLite database, so no PostgreSQL is needed. CI runs Ruff, pytest with a coverage gate, ESLint, Vitest and a production build on every push and pull request.

---

## 🗺️ Roadmap

- [ ] More banks (Axis, Kotak, PNB, and others) with dedicated parsers
- [ ] User-defined categories and rules from the UI
- [ ] Budget goals and alerts
- [ ] Export reports (CSV / PDF)
- [ ] Optional LLM-generated natural-language summaries on top of the current statistical insights
- [ ] Higher test coverage for routers and the ingestion service

---

## 🤝 Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) first, then:

1. Fork the repo and create a feature branch.
2. Make your change and add tests.
3. Make sure `pytest`, `npm test`, and the linters pass.
4. Open a pull request.

---

## 📄 License

Released under the [MIT License](LICENSE).
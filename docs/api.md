# API Reference

All API routes are mounted under `/api/v1`. Interactive OpenAPI documentation is available at `/docs` (Swagger UI) and `/redoc` when the backend is running.

## Authentication Flow

Authentication uses JWT access and refresh tokens stored in **HttpOnly cookies** (`access_token`, `refresh_token`):

1. `POST /api/v1/auth/register` or `POST /api/v1/auth/login` sets both cookies and returns user profile metadata.
2. Protected endpoints validate `access_token` via `app.core.dependencies.get_current_user`.
3. When the access token expires, the frontend calls `POST /api/v1/auth/refresh` to rotate tokens.
4. `POST /api/v1/auth/logout` revokes the refresh token in `revoked_tokens` and clears cookies.

## Endpoints

### Health

| Method | Path | Auth | Description |
| :-- | :-- | :-- | :-- |
| `GET` | `/` | No | Health check (`{"status": "ok", ...}`) |

### Auth (`/api/v1/auth`)

| Method | Path | Auth | Description |
| :-- | :-- | :-- | :-- |
| `POST` | `/api/v1/auth/register` | No | Register a new user account |
| `POST` | `/api/v1/auth/login` | No | Authenticate and issue access/refresh cookies |
| `POST` | `/api/v1/auth/refresh` | Refresh cookie | Rotate access and refresh tokens |
| `POST` | `/api/v1/auth/logout` | Yes | Revoke refresh token and clear cookies |
| `GET` | `/api/v1/auth/me` | Yes | Get current user profile |
| `PUT` | `/api/v1/auth/me` | Yes | Update current user profile |

### Statements (`/api/v1/statements`)

| Method | Path | Auth | Description |
| :-- | :-- | :-- | :-- |
| `POST` | `/api/v1/statements/upload` | Yes | Upload a PDF/CSV statement; returns `PENDING` statement ID and processes in background |
| `GET` | `/api/v1/statements` | Yes | List all statements for the current user |
| `GET` | `/api/v1/statements/{stmt_id}` | Yes | Get a single statement by ID (used for polling status) |
| `DELETE` | `/api/v1/statements/{stmt_id}` | Yes | Delete a statement, its uploaded file, and cascaded transactions |

### Transactions (`/api/v1/transactions`)

| Method | Path | Auth | Description |
| :-- | :-- | :-- | :-- |
| `GET` | `/api/v1/transactions` | Yes | Paginated transactions with filters (`statement_id`, `month`, `category`, `search`, `txn_type`, `date_from`, `date_to`, `sort_by`, `sort_order`) |

### Analytics (`/api/v1/analytics`)

| Method | Path | Auth | Description |
| :-- | :-- | :-- | :-- |
| `GET` | `/api/v1/analytics/summary` | Yes | User-wide summary for all months or `?month=YYYY-MM` |
| `GET` | `/api/v1/analytics/summary/{stmt_id}` | Yes | Summary metrics for a specific statement |
| `GET` | `/api/v1/analytics/categories` | Yes | Category spend breakdown for all months or `?month=YYYY-MM` |
| `GET` | `/api/v1/analytics/categories/{stmt_id}` | Yes | Category spend breakdown for a specific statement |
| `GET` | `/api/v1/analytics/trend` | Yes | Monthly income, expense, and savings trend (`?month=`, `?bank_name=`) |
| `GET` | `/api/v1/analytics/compare` | Yes | Side-by-side comparison for `?ids=1,2` |

### Insights (`/api/v1/insights`)

| Method | Path | Auth | Rate Limit | Description |
| :-- | :-- | :-- | :-- | :-- |
| `GET` | `/api/v1/insights` | Yes | — | List insights for all statements or `?month=YYYY-MM` |
| `GET` | `/api/v1/insights/{stmt_id}` | Yes | — | List insights for a specific statement |
| `POST` | `/api/v1/insights/generate/{stmt_id}` | Yes | `1/minute` | Generate statistical and recurring-payment insights for a statement |

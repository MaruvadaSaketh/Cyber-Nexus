# SupplyChainIQ

SupplyChainIQ includes a FastAPI backend and a React/Vite operations dashboard.

## Requirements
- Python 3.10+
- Optional: Flagsmith Cloud project with a Development environment server-side SDK key

## Setup (PowerShell)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Optional: edit .env and add your server-side Flagsmith environment key
python -m uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs

Health check: http://localhost:8000/health

## Test the strategy endpoint
Use `POST /api/flags/strategy` with:
```json
{
  "shipment_id": "SHIP-1001",
  "supplier_reliability": 0.55,
  "inventory": 100,
  "demand": 250
}
```

## Flagsmith setup
This project uses **Flagsmith Cloud** (the hosted Edge API), not a self-hosted instance. No self-hosted deployment is included or validated.

In the Development environment, create a feature named `ai_decision_strategy` and configure the multivariate string values:
- `rule_based`
- `predictive_ai`
- `multi_agent`

Enable the feature. Keep the server-side environment key in `backend/.env` only. Never expose it in a browser or commit it to Git.

The backend uses the Flagsmith Python SDK's default hosted Edge API endpoint unless a custom `FLAGSMITH_API_URL` is configured.
Without `FLAGSMITH_ENVIRONMENT_KEY`, strategy evaluation safely uses the `rule_based` fallback and returns a warning. Add a valid server-side key to enable remote feature-flag evaluation.
If the key is valid but the feature has not been created yet, the endpoint still returns `rule_based` with a warning naming the missing feature instead of failing.

`POST /api/flags/strategy` returns `feature`, `feature_enabled` (also exposed as `enabled`), `selected_strategy`, `flagsmith_value`, and `warning` when a fallback was used.

### Creating the flag from the command line
A server-side environment key is read-only flag evaluation and cannot create features. To create and enable the flag with the Admin API:

```powershell
cd backend
$env:FLAGSMITH_API_TOKEN="<organisation API token>"
python scripts/create_flagsmith_flag.py
```

The script matches `FLAGSMITH_ENVIRONMENT_KEY` to its environment, creates the `ai_decision_strategy` multivariate feature with `rule_based`, `predictive_ai` and `multi_agent`, and enables it. It is idempotent, so re-running it is safe.

### v2 feature versioning
If the environment has `use_v2_feature_versioning` enabled, the SDK's `/api/v1/flags/` endpoint returns only legacy feature states and omits v2-versioned features. Set `FLAGSMITH_SERVER_KEY` to a server-side SDK key and the client switches to `enable_local_evaluation=True`, which evaluates from the environment document and includes v2 features. Create one with:

```powershell
flagsmith environment key create Development --name supplychainiq-backend
```

The key is server-side only; it never reaches React.

## Included
- FastAPI application and CORS configuration
- Flagsmith SDK client and identity evaluation
- Strategy value validation and safe fallback
- `POST /api/flags/strategy` endpoint
- Dataset-backed analytics API over `datasets/DataCoSupplyChainDataset.csv`
- React dashboard wired to every endpoint
- Backend and frontend test suites

## Dataset API
The backend loads `datasets/DataCoSupplyChainDataset.csv` (180,519 line items, 65,752 orders, 2015-01-01 to 2018-01-31) once at startup and serves it from memory. Override the path with `SUPPLYCHAIN_DATASET_PATH`.

| Endpoint | Purpose |
| --- | --- |
| `GET /api/meta` | Dataset shape, filter options, derivation notes |
| `GET /api/overview` | KPI set, daily activity series, mode split, recent shipments |
| `GET /api/shipments` | Paginated shipments with search, status, sort |
| `GET /api/shipments/{id}` | One shipment with its line items |
| `GET /api/inventory` | Product rollup with margin health |
| `GET /api/suppliers` | Department scorecard with reliability |
| `GET /api/analytics/summary` | KPIs, activity, mode split, regions, departments, status mix |
| `GET /api/analytics/timeseries` | Day/week/month activity series |
| `GET /api/analytics/regions` | Regional performance |
| `GET /api/analytics/departments` | Department performance |

Shared query parameters: `market`, `region`, `mode`, `segment`, `status`, `start`, `end`, `search`, `days`.

### How dataset columns map to the UI
- **Shipments** — one row per `Order Id`, aggregated from its line items. `progress_pct` is the share of the scheduled transit window consumed; `eta_days` is remaining scheduled days.
- **Suppliers** — the dataset has no supplier table, so each `Department Name` is reported as a supplier group. Reliability is its on-time rate, ranked into thirds: Preferred, Monitor, At risk.
- **Inventory** — the dataset has no stock levels, so each `Product Card Id` is reported with units sold, revenue and margin. Status is margin health: Healthy at 12%+, Low at 8-12%, Critical below 8%.

## Tests
```powershell
cd backend
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
python -m pytest -q
cd ..\frontend
npm test
```

## Not yet implemented
The predictive model, multi-agent orchestration, persistent experiment analytics, MCP management workflow, and human approval system are future development phases.

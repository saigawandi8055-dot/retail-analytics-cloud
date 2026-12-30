# Retail Analytics Cloud

**End-to-end retail business intelligence and predictive analytics.**

[![Live Application](https://img.shields.io/badge/Live_Application-Explore_Workspace-168C83?style=for-the-badge)](https://retail-analytics-cloud.vercel.app/)
[![Next.js](https://img.shields.io/badge/Next.js-15-171717?logo=nextdotjs&logoColor=white)](frontend/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Python-009688?logo=fastapi&logoColor=white)](backend/)

**[Live application](https://retail-analytics-cloud.vercel.app/) · [Launch workspace](https://retail-analytics-cloud.vercel.app/workspace) · [Sample dataset](scripts/sample_retail_sales.csv) · [Architecture](docs/ARCHITECTURE.md)**

## Overview

Retail Analytics Cloud transforms raw retail transaction data into actionable business insights. Instead of manually cleaning spreadsheets, preparing charts and running separate ML scripts, users can manage the entire analytical workflow from one web-based workspace.

The platform combines dataset ingestion, data quality assessment, interactive business intelligence, customer segmentation, sales forecasting, an AI analytics assistant and downloadable reports. Analytical outputs are calculated from the active dataset rather than populated with hard-coded dashboard metrics.

Built for retail analysts, business owners and students exploring real-world data analytics workflows.

## Explore the live application

No local installation is required to access the hosted interface.

1. Open [Retail Analytics Cloud](https://retail-analytics-cloud.vercel.app/) and select **Explore as Guest**, or create a private account.
2. Download the [sample retail sales CSV](https://raw.githubusercontent.com/saigawandi8055-dot/retail-analytics-cloud/main/scripts/sample_retail_sales.csv) or prepare your own CSV or Excel file.
3. Upload the dataset, review the automatically detected column mappings and inspect its quality score.
4. Explore the overview dashboard, sales trends, product performance, customer behaviour and regional breakdowns.
5. Run customer segmentation or sales forecasting when the dataset contains sufficient information.
6. Ask the analytics assistant a dataset-specific question and generate a downloadable report.

## Core capabilities

| Module | Functionality |
| --- | --- |
| Workspace | Guest and registered accounts, dataset library, activity history, notifications and saved analyses |
| Data ingestion | CSV, XLSX and XLS uploads, file validation, dataset profiling, duplicate-file detection and confidence-scored retail column mapping with manual correction |
| Data quality | Missing values, duplicate records, invalid types, date issues and outlier detection; quality score, cleaning preview, cleaned-file download and original-data restoration |
| Business intelligence | Revenue, profit, orders and other available KPIs; interactive sales, product, customer and regional analytics with applicable filters |
| Customer segmentation | RFM analysis, feature scaling, K-Means clustering, Elbow and Silhouette evaluation, segment profiles and CSV export |
| Sales forecasting | Daily or monthly time-series analysis, model comparison, historical and projected sales, and evaluation metrics |
| AI assistant | Natural-language dataset questions, backend-computed statistical context, streaming responses, provider fallback and explicitly labelled offline demo mode |
| Reports and exports | Executive PDF reports, multi-sheet Excel workbooks, sanitized CSV exports and report history |

## Analytics workflow

```mermaid
flowchart LR
    A["CSV / Excel"] --> B["Validate & profile"]
    B --> C["Map retail fields"]
    C --> D["Assess & clean data"]
    D --> E["Active dataset"]
    E --> F["BI dashboards"]
    E --> G["RFM segmentation"]
    E --> H["Sales forecasting"]
    E --> I["AI assistant"]
    F --> J["Reports & exports"]
    G --> J
    H --> J
```

### Business intelligence

The overview dashboard brings together available business indicators and sales trends. Dedicated analytics modules support exploration by product, customer and region. KPI availability depends on the columns supplied and mapped in the active dataset.

### Customer segmentation

Customers are grouped using **Recency, Frequency and Monetary value (RFM)**.

- **Recency:** Time since a customer's most recent purchase.
- **Frequency:** Order count, or transaction frequency when an order identifier is unavailable.
- **Monetary value:** Total customer sales.

The service standardizes RFM features using StandardScaler, evaluates K-Means cluster counts using inertia and Silhouette scores, and produces segment-level summaries. The recommended number of clusters is selected using Silhouette evaluation. Segment labels such as Champions and At Risk are derived from cluster profiles.

### Sales forecasting

The forecasting service aggregates historical sales into daily or monthly time series and evaluates available models using chronological rather than randomly shuffled data splits.

| Model | Method |
| --- | --- |
| Moving-average baseline | Benchmark based on recent observed sales |
| Holt exponential smoothing | Trend-based statistical forecasting with Statsmodels |
| XGBoost regressor | Gradient-boosted regression using lag and calendar features |

Models are evaluated using MAE, RMSE and MAPE (where defined). The available model with the lowest reported RMSE is selected for future forecasts. Forecast horizons depend on historical data coverage.

The XGBoost holdout evaluation uses observed lagged values, while future predictions are recursive. Forecasts are estimates, not guaranteed business outcomes.

### AI analytics assistant

The assistant uses configurable, server-side AI providers: **Google Gemini** as the default primary provider, **Groq** as the secondary provider and **OpenAI** as an optional provider.

Dataset questions are supplied with computed statistical context. If live providers are unavailable, supported dataset questions can use deterministic analytical results instead. General-purpose AI responses require a configured and available provider.

Offline Demo Mode is explicitly labelled: dataset calculations use the local analytical engine, while general-purpose examples are prepared demonstrations rather than live AI-generated responses.

## Dataset requirements

A sample CSV and dataset generator are included in [scripts/](scripts/).

| Feature | Mapped fields / minimum data |
| --- | --- |
| Sales analysis | Sales/revenue; order date for time-based trends |
| Product analytics | Product name or identifier, category and sales as available |
| Customer segmentation | Customer ID or name, order date, sales and at least six valid customers |
| Sales forecasting | Order date, sales and at least 12 time periods at the selected granularity |
| Profit and regional analysis | Profit and geographic fields where applicable |

Default limits are configurable:

| Workspace | File size | Rows per dataset | Datasets |
| --- | ---: | ---: | ---: |
| Guest | 10 MB | 100,000 | 3 |
| Registered | 50 MB | 500,000 | 20 |

Guest sessions have a default 24-hour expiry. For public demonstrations, use the included sample or non-sensitive data.

## System architecture

```mermaid
flowchart TD
    U["User / Browser"] --> F["Next.js frontend"]
    F -->|REST API / JWT| B["FastAPI backend"]
    B --> D["Ingestion & quality"]
    B --> A["Pandas / NumPy analytics"]
    B --> M["Scikit-learn / Statsmodels / XGBoost"]
    B --> R["Report generation"]
    B --> L["AI provider integration"]
    B --> DB["SQLite or PostgreSQL"]
    B --> S["Local or Supabase storage"]
```

The frontend handles the workspace UI and visualizations. The backend handles authentication, workspace-scoped datasets, data processing, ML execution, AI provider requests and report generation. Database metadata and uploaded files are managed separately.

### Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | Next.js 15, React 19, TypeScript, Tailwind CSS, Recharts, Lucide |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy |
| Data processing | Pandas, NumPy, OpenPyXL, xlrd |
| Machine learning | Scikit-learn, Statsmodels, XGBoost |
| Persistence | SQLite (local), PostgreSQL and Supabase storage configuration (cloud) |
| Authentication | JWT-based sessions, password hashing and workspace-scoped access |
| AI integration | Gemini, Groq, OpenAI, HTTPX, Server-Sent Events |
| Reporting | ReportLab, OpenPyXL, CSV |
| Deployment and CI | Vercel frontend, Render backend configuration, Docker, GitHub Actions, pytest |

## Repository structure

```text
retail-analytics-cloud/
├── frontend/                  # Next.js UI and API client
│   └── src/
│       ├── app/               # Workspace, BI, ML and reporting pages
│       ├── components/        # Shared navigation and UI
│       └── lib/               # API and session utilities
├── backend/
│   ├── app/
│   │   ├── api/               # REST API routes
│   │   ├── core/              # Configuration, database and security
│   │   ├── models/            # Database models
│   │   └── services/          # Ingestion, analytics, ML, AI and reporting
│   ├── tests/                 # Backend service and API tests
│   ├── Dockerfile
│   └── requirements.txt
├── database/migrations/       # PostgreSQL schema and access policies
├── docs/                      # Technical documentation
├── scripts/                   # Sample data and generator
├── .github/workflows/         # Continuous integration
├── .env.example
└── render.yaml
```

## Developer setup

This section is for contributors who want to run the source code locally. The hosted application is available independently at the link above.

**Prerequisites:** Python 3.12, Node.js 22 and npm (matching the CI environment).

```bash
git clone https://github.com/saigawandi8055-dot/retail-analytics-cloud.git
cd retail-analytics-cloud
```

### Backend

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment:

- Windows PowerShell: `.\.venv\Scripts\Activate.ps1`
- macOS/Linux: `source .venv/bin/activate`

```bash
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

The API uses SQLite and local file storage by default. Interactive API documentation is available under `/docs` on the running backend.

### Frontend

In a separate terminal, from the repository root:

```bash
cd frontend
npm ci
npm run dev
```

Open the local URL printed by Next.js. To connect to a different API instance, set `NEXT_PUBLIC_API_URL` in `frontend/.env.local`.

### Environment and deployment

See [environment configuration](.env.example) and the [deployment guide](docs/DEPLOYMENT.md) for cloud setup. Configure database URLs, allowed origins, storage and server-side secrets for the target environment. Live AI provider keys are optional for core dataset analytics; never commit secret keys or private datasets.

## Testing and continuous integration

The repository includes tests for API health, the guest upload-to-report workflow, CSV sanitization, workspace isolation, assistant context, provider fallback, streaming and usage limits.

With backend dependencies installed:

```bash
cd backend
python -m pytest -v
```

To validate the frontend production build:

```bash
cd frontend
npm ci
npm run build
```

The [GitHub Actions workflow](.github/workflows/ci.yml) is configured to run backend tests and the frontend build on pushes and pull requests targeting main.

## Documentation

- [System architecture](docs/ARCHITECTURE.md)
- [Database design](docs/DATABASE.md)
- [Deployment guide](docs/DEPLOYMENT.md)
- [Technical decisions](docs/DECISIONS.md)
- [Requirements traceability](docs/TRACEABILITY.md)

## Author

Developed by **Sai Gawandi**.

[GitHub](https://github.com/saigawandi8055-dot) · [Explore Retail Analytics Cloud](https://retail-analytics-cloud.vercel.app/)

# Retail Analytics Cloud

A production-oriented, multi-user SaaS business intelligence, data quality, machine learning, and AI analytics platform for retail businesses.

## Key Capabilities
- **Guest & Registered Workspaces**: Immediate exploration in an isolated 24-hour guest workspace, or persistent private workspaces with Supabase Auth / JWT authentication.
- **Data Ingestion & Mapping**: CSV, XLSX, and XLS upload with magic-byte validation, formula-injection protection, automatic confidence-based retail column mapping, and manual override.
- **Data Quality & Cleaning**: Automated quality scoring, missing-value/duplicate/outlier/date/type detection, previewable cleaning operations, undo/restore, and original dataset preservation.
- **Business Analytics**: Real-time KPIs, Sales, Product, Customer, and Regional analytics with interactive filters, drill-downs, and exports.
- **Machine Learning**:
  - **Customer Segmentation**: RFM calculation, StandardScaler, K-Means clustering with Elbow & Silhouette evaluation, and data-driven segment labeling.
  - **Sales Forecasting**: Chronological train/test split (no data leakage), Baseline, Statsmodels (Exponential Smoothing / ARIMA), and XGBoost models with MAE, RMSE, and MAPE evaluation.
- **AI Analytics Assistant**: Verified context retrieval from backend statistics; works with OpenAI/Gemini API keys or falls back gracefully to a deterministic analytical insights engine.
- **Reporting & Exports**: Multi-sheet Excel workbooks, executive PDF reports, and CSV exports.

## Project Structure
```
retail-analytics-cloud/
├── frontend/       # Next.js App Router, TypeScript, Tailwind CSS, Recharts, Lucide
├── backend/        # FastAPI, Pydantic, Pandas, Scikit-learn, Statsmodels, XGBoost
├── database/       # PostgreSQL / Supabase SQL migrations & RLS policies
├── docs/           # Architecture, Database ER, Progress, Decisions, Traceability
├── scripts/        # Sample dataset generator & utility scripts
├── tests/          # End-to-end & integration test suites
└── .github/        # GitHub Actions CI workflows
```

## Quick Start (Local Development)

### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`.

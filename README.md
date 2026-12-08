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

### Backend (FastAPI)
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
Run backend tests:
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
> **Windows Note:** If Windows Smart App Control / Application Control blocks `.pyd` C-extensions (`pandas`, `sqlalchemy`), run the backend via WSL2 or Docker instead:
> ```bash
> docker build -t retail-analytics-api ./backend
> docker run -p 8000:8000 retail-analytics-api
> ```

### Frontend (Next.js)
```powershell
cd frontend
npm run dev
```
Production build & start:
```powershell
cd frontend
npm run build
npm run start
```

Open `http://localhost:3000`.

## AI Assistant Configuration (`backend/.env`)

The AI Assistant uses a **provider-independent architecture** with **Google Gemini** as the primary provider, **Groq** as the automatic secondary fallback, and **OpenAI** as an optional provider. When the primary provider reaches its quota/rate limit, times out, or returns an error, the backend automatically falls back to the next configured provider. All API keys remain strictly on the backend.

Add to `backend/.env`:
```env
AI_PRIMARY_PROVIDER=gemini
AI_SECONDARY_PROVIDER=groq
AI_TIMEOUT_SECONDS=25
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=llama-3.3-70b-versatile
# Optional third provider:
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini
AI_GUEST_MAX_MESSAGES_PER_HOUR=30
AI_REGISTERED_MAX_MESSAGES_PER_HOUR=200
```

### How to Test the AI Assistant
1. Start the backend (`uvicorn app.main:app --reload --port 8000`) and frontend (`npm run dev`).
2. Open `http://localhost:3000/assistant`.
3. Verify the status badge shows `Available: gemini (gemini-3.5-flash-lite)` (or `Fallback Active`, `Unavailable`, `Unconfigured` depending on configuration/network).
4. Ask a general question (e.g., *"What is data analytics?"* or *"Write a Python program to sort a list"*); responses stream live over SSE (`POST /api/assistant/chat/stream`) using pooled HTTP connections with bounded retries on transient network errors.
5. Upload `scripts/sample_retail_sales.csv`, then ask a dataset question (e.g., *"What is the total revenue?"*).
6. **Offline Demo Mode**: Toggle **Offline Demo** in the AI Assistant header (or click **Use Offline Demo Mode** if live providers are unreachable) to use prepared general/coding demos and real local dataset calculations, clearly labeled `OFFLINE DEMO MODE`, with **Retry Live AI** to return to live mode.

### Development Free-Tier vs. Production API Costs
- **Development Free Tier**: Gemini AI Studio and Groq free tiers impose strict requests-per-minute (RPM), tokens-per-minute (TPM), and daily request (RPD) caps. When a free-tier quota is reached, the backend automatically falls back to the secondary provider.
- **Production Paid Tier**: For multi-user production deployments, upgrade to pay-as-you-go billing on Google AI Studio / Vertex AI and Groq (billed per input/output million tokens) and tune `AI_GUEST_MAX_MESSAGES_PER_HOUR` / `AI_REGISTERED_MAX_MESSAGES_PER_HOUR` to control spend.

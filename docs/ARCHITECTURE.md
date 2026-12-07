# System Architecture — Retail Analytics Cloud

## High-Level Architecture
1. **Frontend (`frontend/`)**: Next.js (App Router, TypeScript, Tailwind CSS, Recharts, Lucide). Communicates with FastAPI via typed REST client (`src/lib/api.ts`) using Bearer JWT (registered) or `X-Guest-Token` / guest JWT (guest mode).
2. **Backend (`backend/`)**: FastAPI + Pydantic v2. Modular service layer:
   - `ingestion.py`: Magic-byte validation, size/row limits, CSV formula-injection neutralization, XLSX macro/external-link checks.
   - `mapping.py`: Confidence-scored automatic retail column mapping.
   - `quality.py` & `cleaning.py`: Quality scoring, issue detection, non-destructive cleaning with versioned snapshots & undo.
   - `analytics.py`: Real-time Pandas/NumPy aggregations across KPIs, Sales, Products, Customers, Regions with dynamic filters.
   - `segmentation.py`: RFM + StandardScaler + K-Means + Elbow/Silhouette + cluster profiling.
   - `forecasting.py`: Chronological split, Baseline, Statsmodels, XGBoost, MAE/RMSE/MAPE.
   - `ai_assistant.py`: Verified statistics retrieval + LLM integration (OpenAI/Gemini) + deterministic non-AI fallback.
   - `reports.py`: ReportLab PDF executive reports, OpenPyXL multi-sheet Excel workbooks, sanitized CSV exports.
3. **Database & Storage (`database/`)**:
   - Local development: SQLite (`retail_analytics.db`) + local private storage (`backend/storage/`).
   - Production: Supabase PostgreSQL with Row Level Security (RLS), Supabase Auth, and private Supabase Storage buckets.

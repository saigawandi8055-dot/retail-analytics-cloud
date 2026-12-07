# Requirements Traceability Matrix

| Requirement Area | Implementation Target | Verification |
|---|---|---|
| Guest & Registered Workspaces | `backend/app/core/security.py`, `backend/app/api/auth.py`, `backend/app/api/workspaces.py` | Isolation & expiry pytest |
| Data Upload & Mapping | `backend/app/services/ingestion.py`, `backend/app/services/mapping.py` | CSV/XLSX/XLS & security pytest |
| Data Quality & Cleaning | `backend/app/services/quality.py`, `backend/app/services/cleaning.py` | Quality score & undo pytest |
| Business Analytics | `backend/app/services/analytics.py`, `frontend/src/app/(app)/analytics/*` | Real dataset KPIs & filter tests |
| Customer Segmentation | `backend/app/services/segmentation.py`, `frontend/src/app/(app)/segmentation/page.tsx` | RFM & K-Means pytest |
| Sales Forecasting | `backend/app/services/forecasting.py`, `frontend/src/app/(app)/forecasting/page.tsx` | Chronological split & MAE/RMSE/MAPE pytest |
| AI Analytics Assistant | `backend/app/services/ai_assistant.py`, `frontend/src/app/(app)/assistant/page.tsx` | Fallback & verified-context pytest |
| Reports & Exports | `backend/app/services/reports.py`, `frontend/src/app/(app)/reports/page.tsx` | PDF, Excel, CSV generation pytest |
| Database & RLS | `database/migrations/001_initial_schema.sql`, `docs/DATABASE.md` | Schema & RLS review |

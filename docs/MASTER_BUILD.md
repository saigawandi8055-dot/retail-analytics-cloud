# Master Build Plan — Retail Analytics Cloud

## Phases
- **Phase A — Foundation**: Workspace verification, Git init, monorepo structure, design tokens, documentation, backend & frontend scaffolding.
- **Phase B — Backend & Database**: SQLAlchemy + PostgreSQL/Supabase schema, migrations, RLS policies, Auth (JWT + Supabase Auth support), Guest workspace isolation & expiry, Storage service.
- **Phase C — Data Processing & Analytics**: CSV/XLSX/XLS upload with security checks, preview, confidence-based column mapping, data quality scoring, cleaning engine with undo, KPI/Sales/Product/Customer/Regional analytics.
- **Phase D — Machine Learning**: RFM + K-Means segmentation (Elbow + Silhouette), Chronological Sales Forecasting (Baseline, Statsmodels, XGBoost).
- **Phase E — AI & Reporting**: Verified-context AI Assistant (with deterministic fallback), PDF executive reports, Multi-sheet Excel & CSV exports, report history.
- **Phase F — Security & Quality**: Automated backend pytest suite, frontend/E2E Playwright tests, workspace isolation verification, GitHub Actions CI.
- **Phase G — Deployment**: Vercel, Render/Railway, Supabase production configs & deployment guide.

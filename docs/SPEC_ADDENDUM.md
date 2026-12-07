# Specification Addendum

- **Usage Limits (Configurable Application Defaults)**:
  - Guest: 10 MB max file size, 100,000 max rows, 3 max datasets, 24-hour workspace expiry.
  - Registered: 50 MB max file size, 500,000 max rows, 20 max datasets.
  - Note: These are application-level defaults and do not override hosting provider limits (e.g. Render/Vercel request body limits).
- **Forecasting Horizons**: 7, 30, 90, and 180 days are offered only when the dataset's historical time span is sufficient to support chronological evaluation and projection.

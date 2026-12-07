# Database Architecture — Retail Analytics Cloud

## Overview
Normalized relational schema designed for PostgreSQL (Supabase) with Row Level Security (RLS), and compatible with SQLAlchemy for local SQLite development.

## Entity-Relationship Diagram

```mermaid
erDiagram
    profiles ||--o{ workspaces : owns
    workspaces ||--o{ workspace_members : has
    workspaces ||--o{ datasets : contains
    datasets ||--o{ dataset_columns : defines
    datasets ||--o{ dataset_uploads : tracks
    datasets ||--o{ cleaning_operations : records
    datasets ||--o{ saved_analyses : has
    datasets ||--o{ forecasts : generates
    datasets ||--o{ customer_segments : produces
    datasets ||--o{ reports : exports
    workspaces ||--o{ dashboards : stores
    workspaces ||--o{ ai_conversations : holds
    ai_conversations ||--o{ ai_messages : contains
    workspaces ||--o{ notifications : receives
    workspaces ||--o{ activity_logs : audits
```

## Security & Isolation
- Every tenant-owned table references `workspace_id` with `ON DELETE CASCADE`.
- PostgreSQL RLS policies in `database/migrations/001_initial_schema.sql` enforce that `auth.uid()` must own the workspace or be a member in `workspace_members`.
- FastAPI enforces workspace ownership on every API endpoint prior to data access.

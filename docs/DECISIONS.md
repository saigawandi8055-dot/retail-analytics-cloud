# Architecture & Engineering Decisions

1. **Dual-Mode Database & Storage**: Support zero-config SQLite + local filesystem storage for local development and automated testing, while providing full PostgreSQL + Supabase Auth + Supabase Storage + RLS migrations for cloud deployment.
2. **Guest Mode Isolation**: Guests receive a signed `guest_workspace_id` token with a 24-hour TTL, isolated in its own workspace record with 10 MB / 100k rows / 3 datasets limits.
3. **Non-Destructive Cleaning**: Original uploaded files are preserved immutably; cleaning operations create versioned cleaned snapshots and record an audit trail in `cleaning_operations`, enabling undo/restore.
4. **No Silent Low-Confidence Mapping**: Column auto-mapping assigns a confidence score (0.0–1.0) and only auto-applies mappings >= 0.75; lower-confidence fields are flagged for explicit user confirmation.
5. **Deterministic AI Fallback**: When `OPENAI_API_KEY` and `GEMINI_API_KEY` are absent, the AI Assistant uses a structured analytical rule engine over verified backend statistics so the product remains 100% useful without paid API keys.

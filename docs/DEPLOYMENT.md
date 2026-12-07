# Deployment Guide — Retail Analytics Cloud

## 1. Supabase (PostgreSQL + Auth + Storage)
1. Create a new Supabase project.
2. Run `database/migrations/001_initial_schema.sql` in the Supabase SQL Editor.
3. Create a private Storage bucket named `datasets`.
4. Copy the PostgreSQL connection string (`DATABASE_URL`), `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, and `SUPABASE_JWT_SECRET`.

## 2. Backend (Render or Railway)
1. Connect this repository to Render (`render.yaml` is preconfigured) or Railway (using `backend/Dockerfile`).
2. Set environment variables:
   - `APP_ENV=production`
   - `SECRET_KEY` (random 32+ char string)
   - `DATABASE_URL` (Supabase PostgreSQL URI)
   - `BACKEND_CORS_ORIGINS` (your Vercel frontend URL, e.g. `https://retail-analytics-cloud.vercel.app`)
   - Optional: `OPENAI_API_KEY` or `GEMINI_API_KEY`

## 3. Frontend (Vercel)
1. Import the repository into Vercel with Root Directory set to `frontend`.
2. Set environment variables:
   - `NEXT_PUBLIC_API_URL` (your deployed Render/Railway backend URL)
   - `NEXT_PUBLIC_SUPABASE_URL` & `NEXT_PUBLIC_SUPABASE_ANON_KEY` (if using Supabase client auth)
3. Deploy.

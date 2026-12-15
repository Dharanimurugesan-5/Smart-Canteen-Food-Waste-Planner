# Deployment Guide (ML-05)

This project includes ready-to-use deployment configurations without requiring any external paid services until you choose to deploy.

## 1. Option A — Local Production Stack via Docker Compose
1. Ensure Docker Desktop is installed.
2. Copy `.env.example` to `.env` and set a strong `SECRET_KEY` and `MYSQL_PASSWORD`.
3. Build and start MySQL 8.0, Flask Backend, and Nginx-served React Frontend:
   ```bash
   docker compose up --build -d
   ```
4. Seed the containerized database once healthy:
   ```bash
   docker compose exec backend python -m database.init_db
   ```
5. Access the app at `http://localhost:5173`.

## 2. Option B — Separate Managed Hosting (Free / Student Tiers)
1. **MySQL Database**: Provision a MySQL 8.0 instance (e.g., Railway, Aiven, or institutional server). Execute `database/schema.sql` and `database/seed.sql`.
2. **Flask Backend**:
   - Build from `backend/Dockerfile` or run `gunicorn` / `python -m backend.app`.
   - Set environment variables: `DATABASE_URL`, `SECRET_KEY`, `FRONTEND_ORIGIN`.
   - Ensure `ml/artifacts/demand_model_bundle.joblib` is included or generated on release.
3. **React Frontend (`frontend/`)**:
   - Set `VITE_API_BASE_URL=https://your-backend-domain.com/api`.
   - Run `npm run build` and deploy `frontend/dist/` to Vercel, Netlify, or Nginx (`frontend/nginx.conf`).

# Deployment Guide

This document outlines two supported ways to deploy the Lifting Analytics
stack to the cloud: an **all‑in Railway** solution and a modular
approach using **Supabase**, **Fly.io** and **Vercel**.

## Path A – Railway (backend, DB and optionally frontend)

Railway can host both your PostgreSQL database and the FastAPI
application.  You may also deploy the static frontend as a separate
service or serve it from a CDN.

### 1. Create a Railway project

1. Sign in at <https://railway.app> and create a new project.
2. Add a **PostgreSQL** plugin to the project.  Once provisioned,
   copy the **Connection URL** – this will be your `DATABASE_URL`.

### 2. Deploy the backend

1. Add a new **Service** to the project and choose **Deploy from
   Repository**.  Connect your GitHub repository and select the
   `backend/` folder.  Railway will build the `backend/Dockerfile`.
2. Set environment variables in the service settings:

   | Key               | Value                                |
   |-------------------|--------------------------------------|
   | `DATABASE_URL`    | the connection string from the DB     |
   | `ALLOWED_ORIGINS` | your frontend URL (e.g. https://yourdomain.vercel.app) |
3. Expose port `8000` and set the health check path to `/healthz`.
4. Deploy.  Railway will build and run the Dockerfile, starting
   `uvicorn` with the FastAPI app.

### 3. (Optional) Deploy the frontend on Railway

You can deploy the React app as a static service in the same
project:

1. Add another **Service** and select **Static**.  Point it to the
   `frontend/` directory and set the build command to `npm install && npm run build`.
2. Set the **Output directory** to `frontend/dist`.
3. Define `VITE_API_URL` in the service’s variables to your backend
   URL (e.g. `https://your-backend.up.railway.app`).
4. Deploy.

## Path B – Supabase + Fly + Vercel

This approach separates concerns: Supabase for the database, Fly for
the backend and Vercel for the frontend.

### 1. Supabase (PostgreSQL)

1. Create a new project at <https://app.supabase.com>.
2. Navigate to **Project Settings → Database → Connection String** and
   copy the PostgreSQL connection string (e.g., `postgresql://username:password@db.supabase.co:5432/postgres`).
3. Set this value as `DATABASE_URL` for the backend.
4. Apply the schema by running Alembic migrations locally or via Fly
   after deployment:

   ```bash
   # locally (requires Python and dependencies)
   DATABASE_URL=<your-connection-string> alembic upgrade head

   # or via Fly after deployment
   fly ssh console -C "alembic upgrade head"
   ```

### 2. Fly.io (backend)

1. Install the Fly CLI from <https://fly.io/docs/flyctl/>.
2. In the `backend/` directory, run `fly launch --no-deploy`.  This
   generates a `fly.toml` file; you can use the provided one in
   this repository or edit it to match your settings.
3. Set secrets/environment variables:

   ```bash
   fly secrets set DATABASE_URL="<your Supabase connection string>" \
     ALLOWED_ORIGINS="https://your-frontend.vercel.app"
   ```

4. Deploy:

   ```bash
   fly deploy
   ```

   Fly will build the Docker image using `backend/Dockerfile` and
   expose port `8000`.  A health check endpoint `/healthz` is defined
   in the app.

### 3. Vercel (frontend)

1. Push the repository to GitHub if you haven’t already.
2. Sign in to <https://vercel.com> and import the project.  Specify
   `frontend/` as the root directory and set the build command to
   `npm install && npm run build`.  The output directory should be `frontend/dist`.
3. Define the environment variable `VITE_API_URL` to point to your
   Fly backend (e.g. `https://lifting-analytics.fly.dev`).
4. Deploy.  Vercel will build and host the static assets globally.

## Production Dockerfile tweaks

The provided `backend/Dockerfile` is suitable for both development and
production.  For better performance in production, consider using a
multi‑stage build and adjusting `uvicorn` parameters:

```dockerfile
FROM python:3.11-slim AS base
WORKDIR /app

# Install dependencies
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY backend/app ./app
COPY backend/alembic ./alembic
COPY backend/alembic.ini .

# Runtime image
FROM python:3.11-slim
WORKDIR /app
COPY --from=base /usr/local/lib/python3.11/site-packages/ /usr/local/lib/python3.11/site-packages/
COPY --from=base /app /app

ENV PYTHONUNBUFFERED=1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
```

This setup installs dependencies in a separate stage and copies only
the resulting artefacts into the runtime image.  `--proxy-headers` and
`--forwarded-allow-ips=*` allow correct handling of X‑Forwarded headers
when running behind load balancers or reverse proxies.

## Sample curl commands

After deploying, you can verify the API with curl (replace the domain
with your own backend URL):

```bash
# Health check
curl https://lifting-analytics.fly.dev/healthz

# Bodyweight & calories with smoothing
curl "https://lifting-analytics.fly.dev/api/v1/analytics/bw-calories-overlay?smooth=7"

# Estimate a one‑rep max
curl -X POST https://lifting-analytics.fly.dev/api/v1/estimates/one-rm \
  -H 'Content-Type: application/json' \
  -d '{"exercise_id": 1, "weight": 255, "reps": 3}'
```

Each endpoint should respond with JSON.  If CORS is configured
correctly, your frontend will be able to call these APIs from the
browser.
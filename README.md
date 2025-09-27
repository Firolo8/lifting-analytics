# Lifting Analytics

Lifting Analytics is a monorepo that helps lifters track and analyse their workouts, nutrition and bodyweight data.  Built with modern technologies across the stack, it aims to provide a fast and pleasant logging experience while laying down a flexible foundation for future enhancements such as exercise libraries, periodised programs and user authentication.

## Features

* **Fast workout logging** – Start from a reusable program template (sets/reps/RPE) and modify on the fly.
* **1RM estimator** – Calculate estimated one‑rep maxes using Epley, Brzycki or Lombardi formulas with optional RPE adjustment.
* **Analytics dashboard** – See PR/1RM timelines, training volume over time, set distributions by intensity/RPE, bodyweight & calorie overlays and lift‑specific progress charts.
* **Data importers** – Import workouts from your notes and MacroFactor CSV exports. Re‑imports are idempotent.
* **Clean architecture** – Separates domain models, API layers and persistence, making it easy to extend.
* **Accessibility & responsive UI** – Uses Tailwind and shadcn/ui to deliver an inclusive experience on desktop and mobile.

## Monorepo Structure

The repository is organised into three main packages:

| Path            | Description                                                        |
|-----------------|--------------------------------------------------------------------|
| `backend/`      | FastAPI application, SQLAlchemy models, Pydantic schemas and tests |
| `frontend/`     | Vite + React + TypeScript UI with Tailwind and shadcn/ui           |
| `infra/`        | Docker Compose, database volumes and supporting infrastructure      |
| `.devcontainer/`| Configuration for VS Code dev containers                            |

There is also a `.github/workflows/` folder containing the GitHub Actions CI workflow, a `.pre‑commit‑config.yaml` for code quality hooks, and a `LICENSE` file.

### Backend

The backend is a FastAPI service that exposes a REST API for workout logs and analytics.  It uses SQLAlchemy for data access and Alembic for migrations.  Pydantic models define the shape of requests and responses.

Key files:

* `app/main.py` – Creates the FastAPI application and includes API routers.
* `app/core/config.py` – Reads configuration from environment variables.
* `app/core/database.py` – Sets up the SQLAlchemy engine and session.
* `app/models/` – SQLAlchemy models.
* `app/schemas/` – Pydantic schemas for request/response bodies.
* `app/api/` – Route definitions (currently versioned under `v1/`).
* `app/crud/` – CRUD helpers for interacting with the database.
* `alembic/` – Alembic environment and migration scripts.

### Domain schema

The domain consists of users, exercises, workouts, sets and auxiliary tables for nutrition, bodyweight and program templates.  Alembic migrations create all of these tables as well as analytic views:

* **users** – Basic user information (email and display name).
* **exercises** – Global or per‑user exercise catalogue with unique names.
* **workouts** – Grouping of sets performed by a user on a given date.
* **sets** – Individual sets within a workout; includes weight, reps, RPE and notes.
* **bodyweight_entries** and **nutrition_entries** – Daily tracking of weight and macro intake.
* **program_templates** and **program_template_exercises** – Structures for templated training blocks.
* **one_rep_max_estimates** – Stores estimated 1RMs using Epley, Brzycki and Lombardi formulas.

Several materialised views summarise performance:

* **v_pr_per_exercise** – Best set (by estimated 1RM) per exercise per day.
* **v_weekly_volume_by_exercise** – Weekly training volume per exercise.
* **v_rolling_one_rm_30d** – 30‑day rolling median of estimated 1RM per exercise.

Run `make db` from the repository root to apply all migrations.

### Frontend

The frontend is built with Vite and React.  It uses TypeScript for type safety, Tailwind CSS for styling and shadcn/ui components for accessible UI primitives.  Recharts is included for charting.  The project is intentionally minimal at this stage; you are encouraged to iterate on the design as you build the dashboard.

Key files:

* `src/main.tsx` – Entrypoint that hydrates the React application.
* `src/App.tsx` – Root component that sets up routing and layout.
* `vite.config.ts` – Vite configuration, including React plugin and env prefixes.
* `tailwind.config.ts` – Tailwind CSS configuration and shadcn integration.
* `tsconfig.json` – TypeScript compiler configuration.

### Infrastructure

Docker Compose (`infra/docker-compose.yml`) orchestrates the services needed for development:

* **PostgreSQL** – Stores workout, nutrition and bodyweight data.
* **Backend** – Runs the FastAPI application on port `8000`.
* **Frontend** – Serves the built React app from port `3000`.

You can also develop locally without Docker by running each package individually.

## Getting Started

The project can be run either locally or with Docker.  You will need Python 3.11 and Node 18 if you choose the local path.

### Environment variables

Both the backend and frontend are configured via environment variables.  The table below lists the most important ones:

| Variable             | Example value                                          | Purpose                                    |
|----------------------|---------------------------------------------------------|--------------------------------------------|
| `DATABASE_URL`       | `postgresql+psycopg2://user:pass@db:5432/lifting`      | Connection string for the PostgreSQL DB     |
| `ALLOWED_ORIGINS`    | `http://localhost:5173`                                | Comma‑separated list of frontend origins    |
| `VITE_API_URL`       | `http://localhost:8000`                                | Base URL for API requests in the frontend   |
| `PORT`               | `8000` (backend) / `5173` (frontend)                   | Service ports when running locally          |

If you deploy to managed platforms (Railway, Fly, Vercel), the corresponding dashboards let you define these values.  See [deploy.md](deploy.md) for details.

### Using Docker Compose

1. **Clone the repository** and navigate to its root:

   ```bash
   git clone https://your-repo-url/lifting-analytics.git
   cd lifting-analytics
   ```

2. **Copy and customise environment variables**:

   ```bash
   cp backend/.env.example backend/.env
   cp frontend/.env.example frontend/.env
   # Edit the .env files to suit your environment if necessary
   ```

3. **Start the services**:

   ```bash
   docker compose -f infra/docker-compose.yml up --build
   ```

   This command builds and starts the PostgreSQL database, backend and frontend containers.  The API will be available at <http://localhost:8000> and the frontend at <http://localhost:3000> once the build completes.  Hot‑reloading is enabled for the backend via `uvicorn --reload`.

4. **Run Alembic migrations** (from another terminal if the backend doesn’t initialise the schema automatically):

   ```bash
   docker compose -f infra/docker-compose.yml exec backend alembic upgrade head
   ```

### Running Locally Without Docker

Follow these steps if you prefer to run the backend and frontend directly on your machine:

1. **Backend**

   ```bash
   # Create and activate a virtual environment
   python3 -m venv .venv
   source .venv/bin/activate

   # Install dependencies
   pip install --upgrade pip
   pip install -r backend/requirements.txt

   # Create an .env file and set DATABASE_URL, etc.
   cp backend/.env.example backend/.env

   # Run database migrations
   (cd backend && alembic upgrade head)

   # Start the FastAPI server
   uvicorn backend.app.main:app --reload
   ```

2. **Frontend**

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

   The frontend dev server will run on <http://localhost:5173> by default.

## Architecture

The system is organised into three layers: a React + TypeScript frontend, a FastAPI backend with SQLAlchemy and Alembic, and a PostgreSQL database.  A simplified architecture diagram is shown below:

```mermaid
graph LR
  subgraph Frontend
    F[React \n Vite \n Tailwind]
  end
  subgraph Backend
    B[FastAPI \n SQLAlchemy]
  end
  subgraph Database
    D[(PostgreSQL)]
  end
  F -->|REST JSON| B
  B -->|SQL| D
```

Static assets (HTML, JS, CSS) are served by the frontend container in production, while API calls target the backend.  The backend reads and writes to the database and exposes analytics endpoints consumed by the charts in the UI.

### Screenshots

Below are placeholders illustrating the major pages.  Replace these with real screenshots after deploying the application:

| Page       | Preview |
|------------|---------|
| Dashboard  | ![Dashboard screenshot](placeholder_light_gray_block.png) |
| Log        | ![Log page screenshot](placeholder_light_gray_block.png) |
| Templates  | ![Templates screenshot](placeholder_light_gray_block.png) |
| Analytics  | ![Analytics screenshot](placeholder_light_gray_block.png) |

### Data privacy

This project is intended for personal data logging.  Do **not** use it to store sensitive or regulated data (e.g., medical records).  The provided Docker Compose file stores data in a local PostgreSQL volume; if you deploy to the cloud, ensure that your database provider enforces encryption at rest and restricts access via credentials and IP allow‑lists.

### Roadmap

Key features planned for future releases include:

- **Exercise library & search** – centralise exercise definitions with muscle groups, equipment and video links.
- **Mesocycle templates** – organise programs into blocks or mesocycles with progression schemes.
- **Authentication & multi‑user support** – allow multiple users with secure sign‑up and login.
- **Mobile app** – develop a PWA or native app for logging on the go.
- **Advanced analytics** – add heatmaps, correlation matrices and personalised recommendations.

## CSV Import & Seeding

To populate the database with historical workouts captured in CSVs, an ETL script is provided.  Copy your data files into the `data/` directory and run the following from the repo root:

```bash
make seed
```

This command performs two steps:

1. Runs all database migrations via Alembic (`make db`).
2. Executes `python -m app.etl.import_workouts_csv --data-dir ../data --user-id 1`, which upserts a default user with `id=1` and imports workouts, exercises and sets from the CSVs.  The import is idempotent; re‑running will not duplicate rows thanks to unique constraints.

After seeding, you can inspect counts using SQL queries or by extending the API to expose statistics.  The ETL script reads from the following files in `data/` (file names may include numeric suffixes):

* `workout_sessions*.csv`
* `workout_exercises*.csv`
* `workout_sets_improved*.csv`

Ensure these files are present before running the import.  The script parses dates, normalises exercise names and assigns set indices automatically.

### Importing MacroFactor Exports

If you track your bodyweight and nutrition in the MacroFactor app, you can import those logs via a dedicated script.  MacroFactor exports data as an Excel workbook with multiple sheets; convert the **Scale Weight** and **Calories & Macros** sheets to CSV files (most spreadsheet editors support “Save as CSV”).  The importer expects the following headers by default (case‑insensitive):

- **weights.csv** — must contain columns for `date`, `weight` and optionally `unit` (``lb`` or ``kg``).  If the unit column is omitted, weights are assumed to be kilograms.  Dates may be formatted as `YYYY-MM-DD`, `MM/DD/YYYY` or `M/D/YY`.
- **nutrition.csv** — must contain columns for `date`, `calories`, `protein_g`, `carbs_g` and `fat_g`.

To run the importer inside Docker, use the provided Makefile target.  Example:

```bash
make import-macrofactor WEIGHTS=./data/weights.csv NUTRITION=./data/nutrition.csv USER=1
```

This command will execute the following inside the backend container:

```bash
python -m app.etl.import_macrofactor \
  --weights-csv ./data/weights.csv \
  --nutrition-csv ./data/nutrition.csv \
  --user-id 1
```

You can add `--dry-run` to see how many rows would be inserted or updated without writing to the database.  If your CSV uses different column names, pass a JSON file via `--map-json` to override the defaults.  For example, the following mapping file remaps MacroFactor's column names to the expected ones:

```json
{
  "weight": "Weight (lbs)",
  "calories": "Calories (kcal)",
  "protein_g": "Protein (g)",
  "carbs_g": "Carbs (g)",
  "fat_g": "Fat (g)"
}
```

Then run:

```bash
python -m app.etl.import_macrofactor --weights-csv weights.csv --nutrition-csv nutrition.csv \
  --user-id 1 --map-json mapping.json
```

#### Troubleshooting

* **Date parsing errors** – The importer supports several common date formats (YYYY‑MM‑DD, MM/DD/YYYY, M/D/YY).  If your dates are not recognised, ensure they match one of these formats or adjust them in a spreadsheet editor before importing.
* **Unit conversions** – When a `unit` column is present in the weights CSV and contains `lb` or `lbs`, values are converted to kilograms automatically.  If no unit is specified, kilograms are assumed.
* **Duplicates** – The importer uses `user_id` and `date` as a composite key for both bodyweight and nutrition tables.  Running the import multiple times will update existing rows rather than inserting duplicates.

## Development Tools

### Pre‑commit Hooks

This repository uses pre‑commit to enforce formatting and linting standards.  After cloning, run:

```bash
pip install pre-commit
pre-commit install
```

This will set up Git hooks that automatically run ruff, black, isort, mypy and eslint on every commit.

### GitHub Actions CI

The GitHub Actions workflow defined in `.github/workflows/ci.yml` runs on every push and pull request.  It performs the following:

* Installs Python dependencies and runs Black, Ruff, isort and mypy on the backend.
* Runs backend tests with pytest against a PostgreSQL service.
* Installs Node dependencies, lints the frontend and builds the production bundle.

By automating these checks, the workflow helps ensure that code pushed to the repository remains clean and functional.

## Contributing & Extending

This project is designed to be extensible.  When adding new features (e.g., a richer exercise library or mesocycle programming templates), follow the existing conventions:

* Keep business logic in the `backend/app` layer, separate from API routing.
* Use Alembic migrations for all schema changes.
* Write tests to cover your code.
* Use React hooks and context to manage state in the frontend, and keep presentation components generic.

Feel free to open issues or pull requests if you have suggestions or improvements.

## License

This project is licensed under the terms of the MIT license.  See the [LICENSE](LICENSE) file for details.
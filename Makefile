## Makefile for lifting-analytics

.PHONY: db seed

# Run Alembic migrations to latest head
db:
	cd backend && alembic upgrade head

# Seed the database with a default user and import workouts from CSVs
seed: db
	cd backend && python -m app.etl.import_workouts_csv --data-dir ../data --user-id 1
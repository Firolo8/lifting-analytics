## Makefile for lifting-analytics

.PHONY: db seed

# Run Alembic migrations to latest head
db:
	cd backend && alembic upgrade head

# Seed the database with a default user and import workouts from CSVs
seed: db
	cd backend && python -m app.etl.import_workouts_csv --data-dir ../data --user-id 1

# Import weight and nutrition logs from MacroFactor CSV exports.
# Usage: make import-macrofactor WEIGHTS=./path/weights.csv NUTRITION=./path/nutrition.csv USER=1
.PHONY: import-macrofactor
import-macrofactor:
	docker compose -f infra/docker-compose.yml exec backend \
	  bash -lc "python -m app.etl.import_macrofactor --weights-csv $(WEIGHTS) --nutrition-csv $(NUTRITION) --user-id $(USER)"
.PHONY: db-init db-reset validate load report osm-extract matrix eval-baseline eval-m2 eval-final run-api run-web build-web test lint

eval-baseline:
	uv run python -m eval.run_baseline

eval-m2:
	uv run python -m eval.run_m2_eval

eval-final:
	uv run python -m eval.run_final_eval

run-api:
	uv run uvicorn api.main:app --reload --port 8000

run-web:
	cd web && npm run dev

build-web:
	cd web && npm run build

db-init:
	uv run python -m etl.db --init

db-reset:
	uv run python -m etl.db --reset

validate:
	uv run python -m etl.validate_data

load:
	uv run python -m etl.load

report:
	uv run python -m etl.validate_data --write-report

osm-extract:
	uv run python -m collectors.extract_osm_nb

matrix:
	uv run python -m routing.build_matrix

test:
	uv run pytest -q

lint:
	uv run ruff check .

.PHONY: db-init validate load report osm-extract matrix test lint

db-init:
	uv run python -m etl.db --init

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

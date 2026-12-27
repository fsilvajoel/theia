.PHONY: verificar cobertura

verificar:
	uv sync --locked
	uv run ruff check src tests
	uv run ruff format --check src tests
	uv run mypy src tests
	uv run lint-imports
	uv run pytest -m "not integracao"

cobertura:
	uv run pytest -m "not integracao" -n auto --cov --cov-report= -p no:cacheprovider
	uv run coverage combine
	uv run coverage report

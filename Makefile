.PHONY: verificar

verificar:
	uv sync --locked
	uv run ruff check src tests
	uv run ruff format --check src tests
	uv run mypy src tests
	uv run lint-imports
	uv run pytest -m "not integracao"

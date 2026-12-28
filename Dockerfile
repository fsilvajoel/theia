FROM python:3.13-slim

WORKDIR /app

RUN pip install uv

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-cache --no-dev --no-install-project

COPY . .
RUN uv sync --frozen --no-cache --no-dev
ENV PATH="/app/.venv/bin:$PATH"

CMD ["uvicorn", "tehia.apps.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]

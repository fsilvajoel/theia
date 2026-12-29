FROM python:3.13-slim

WORKDIR /app

# O processo roda sem root. O código continua do root (só leitura); nenhum serviço desta imagem
# grava em disco nem monta volume.
RUN groupadd --system --gid 10001 tehia \
    && useradd --system --uid 10001 --gid tehia --create-home --home-dir /home/tehia tehia

RUN pip install uv
# Sem root o Python não grava .pyc em /app: compila já no build.
ENV UV_COMPILE_BYTECODE=1
# O uv baixa o Python do .python-version; o padrão (/root) é ilegível sem root.
ENV UV_PYTHON_INSTALL_DIR=/opt/python

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-cache --no-dev --no-install-project

COPY . .
RUN uv sync --frozen --no-cache --no-dev \
    && .venv/bin/python -m compileall -q -x '/tests?/' src migrations /opt/python/*/lib/python3.13
ENV PATH="/app/.venv/bin:$PATH"
# Numérico: o HOME (usado pelo libpq) vem do /etc/passwd.
USER 10001:10001

CMD ["uvicorn", "tehia.apps.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]

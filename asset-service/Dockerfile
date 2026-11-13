# syntax=docker/dockerfile:1

FROM ghcr.io/astral-sh/uv:0.10.9 AS uv

FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:${PATH}"

WORKDIR /app

COPY --from=uv /uv /uvx /bin/
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY alembic.ini ./
COPY alembic ./alembic
COPY src ./src
COPY scripts ./scripts
RUN uv sync --frozen --no-dev && chmod +x scripts/start-container.sh

RUN useradd --create-home --uid 10001 assetflow
USER assetflow

EXPOSE 8000

CMD ["/app/scripts/start-container.sh"]

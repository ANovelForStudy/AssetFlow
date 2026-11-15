FROM ghcr.io/astral-sh/uv:0.13.5 AS uv
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_LINK_MODE=copy PATH="/app/.venv/bin:${PATH}"
WORKDIR /app
COPY --from=uv /uv /bin/uv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
COPY alembic ./alembic
COPY alembic.ini ./
RUN useradd --uid 10001 --create-home assetflow
USER assetflow
EXPOSE 8000
CMD ["uvicorn", "src.setup.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]

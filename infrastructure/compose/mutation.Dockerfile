FROM ghcr.io/astral-sh/uv:0.10.9 AS uv
FROM python:3.13-slim
COPY --from=uv /uv /bin/uv
WORKDIR /app
ENV UV_LINK_MODE=copy
COPY asset-service/pyproject.toml asset-service/uv.lock ./
RUN uv sync --locked --group mutation
COPY asset-service/src assetflow_mutation_target
COPY asset-service/tests/unit tests/unit
COPY asset-service/tests/conftest.py tests/conftest.py
COPY utilites/prepare-mutation.py /tmp/prepare-mutation.py
COPY infrastructure/compose/mutation.toml /tmp/mutation.toml
RUN /app/.venv/bin/python /tmp/prepare-mutation.py && cat /tmp/mutation.toml >> pyproject.toml
ENTRYPOINT ["uv", "run", "--no-sync", "mutmut"]
CMD ["run", "--max-children", "2"]

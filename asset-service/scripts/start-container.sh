#!/bin/sh
set -eu

alembic upgrade head
exec uvicorn src.setup.app:create_app --factory --host 0.0.0.0 --port 8000 --no-access-log

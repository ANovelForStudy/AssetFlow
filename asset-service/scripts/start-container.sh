#!/bin/sh
set -eu

alembic upgrade head
exec litestar --app src.main:app run --host 0.0.0.0 --port 8000

#!/bin/sh
set -eu

# Apply migrations once from the web container. Celery containers wait for the
# API healthcheck and set RUN_MIGRATIONS=false to avoid concurrent upgrades.
if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
    alembic upgrade head
fi

exec "$@"

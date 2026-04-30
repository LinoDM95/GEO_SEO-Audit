"""Local / solo-development settings.

Defaults to SQLite (via base.py) and runs Celery tasks synchronously so the API
runs without any external service. Set CELERY_BROKER_URL in .env to opt into a
real broker (Redis) and disable EAGER mode by setting CELERY_EAGER=false.
"""
from .base import *  # noqa: F401,F403

DEBUG = True
ALLOWED_HOSTS = ["*"]

# Default: run Celery tasks synchronously (no Redis required for solo dev).
CELERY_TASK_ALWAYS_EAGER = env.bool("CELERY_EAGER", default=True)
CELERY_TASK_EAGER_PROPAGATES = True

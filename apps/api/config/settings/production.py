"""Production settings.

Requires PostgreSQL + Redis to be configured via environment variables.
Hardens Django for HTTPS-only operation and disables permissive defaults.
"""
from .base import *  # noqa: F401,F403

DEBUG = False

# Security: HTTPS / HSTS / cookies
SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)
SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=31536000)  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
X_FRAME_OPTIONS = "DENY"

# Celery: real broker required, no eager mode
CELERY_TASK_ALWAYS_EAGER = False

if not env("CELERY_BROKER_URL", default=""):
    raise RuntimeError(
        "CELERY_BROKER_URL must be set in production (e.g. redis://...)."
    )

# Database: enforce PostgreSQL via env vars (base.py picks it up automatically
# when POSTGRES_HOST is set)
if not env("POSTGRES_HOST", default=""):
    raise RuntimeError(
        "POSTGRES_HOST must be set in production. SQLite is not supported here."
    )

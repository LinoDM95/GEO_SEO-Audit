"""Celery application bootstrap.

In local/solo mode, settings.CELERY_TASK_ALWAYS_EAGER is True, so tasks run
synchronously without a real broker. See config.settings.local / production.
"""
import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")

app = Celery("geoaudit")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

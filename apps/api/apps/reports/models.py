import secrets

from django.db import models

from apps.scans.models import Scan


class ReportVisibility(models.TextChoices):
    FREE = "free", "Free"
    FULL = "full", "Full"


class Report(models.Model):
    scan = models.OneToOneField(Scan, on_delete=models.CASCADE, related_name="report")
    visibility = models.CharField(
        max_length=8, choices=ReportVisibility.choices, default=ReportVisibility.FREE
    )
    is_paid_unlocked = models.BooleanField(default=False)
    public_share_token = models.CharField(max_length=64, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @staticmethod
    def generate_token() -> str:
        return secrets.token_urlsafe(24)

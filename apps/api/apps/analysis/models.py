from django.db import models

from apps.scans.models import Scan


class AnalysisResult(models.Model):
    SCORING_VERSION = "1.0.0"

    scan = models.OneToOneField(Scan, on_delete=models.CASCADE, related_name="analysis")
    scoring_version = models.CharField(max_length=16, default=SCORING_VERSION)

    technical_score = models.PositiveSmallIntegerField(default=0)
    seo_score = models.PositiveSmallIntegerField(default=0)
    content_score = models.PositiveSmallIntegerField(default=0)
    entity_score = models.PositiveSmallIntegerField(default=0)
    geo_score = models.PositiveSmallIntegerField(default=0)
    overall_score = models.PositiveSmallIntegerField(default=0)

    summary = models.TextField(blank=True, default="")
    strengths = models.JSONField(default=list, blank=True)
    weaknesses = models.JSONField(default=list, blank=True)
    recommendations = models.JSONField(default=list, blank=True)
    raw_analysis = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

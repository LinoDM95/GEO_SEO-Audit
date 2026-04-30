from django.contrib import admin

from .models import AnalysisResult


@admin.register(AnalysisResult)
class AnalysisResultAdmin(admin.ModelAdmin):
    list_display = ("scan", "overall_score", "scoring_version", "created_at")
    readonly_fields = ("scan", "raw_analysis")

from django.contrib import admin

from .models import CrawledPage, Scan, TechnicalFinding


@admin.register(Scan)
class ScanAdmin(admin.ModelAdmin):
    list_display = (
        "id", "seed_url", "status", "phase", "progress_percent",
        "pages_crawled", "pages_failed", "created_at",
    )
    list_filter = ("status", "phase", "scan_type")
    search_fields = ("seed_url", "id")
    readonly_fields = ("id",)


@admin.register(CrawledPage)
class CrawledPageAdmin(admin.ModelAdmin):
    list_display = ("scan", "url", "status_code", "word_count", "response_time_ms")
    list_filter = ("status_code",)
    search_fields = ("url",)


@admin.register(TechnicalFinding)
class TechnicalFindingAdmin(admin.ModelAdmin):
    list_display = ("scan", "category", "severity", "title")
    list_filter = ("severity", "category")
    search_fields = ("title",)

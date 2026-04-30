import uuid

from django.db import models

from apps.core.models import TimeStampedModel
from apps.projects.models import Project


class ScanStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    RUNNING = "running", "Running"
    COMPLETED = "completed", "Completed"
    PARTIAL = "partial", "Partial"
    FAILED = "failed", "Failed"


class ScanType(models.TextChoices):
    FREE = "free", "Free"
    FULL = "full", "Full"
    MONITORING = "monitoring", "Monitoring"


class ScanPhase(models.TextChoices):
    QUEUED = "queued", "Queued"
    VALIDATING = "validating", "Validating URL"
    ROBOTS = "robots", "Reading robots.txt"
    SITEMAP = "sitemap", "Reading sitemap"
    CRAWLING = "crawling", "Crawling pages"
    ANALYZING = "analyzing", "Analyzing content"
    SCORING = "scoring", "Scoring"
    REPORTING = "reporting", "Building report"
    DONE = "done", "Done"


class Scan(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="scans")

    seed_url = models.URLField(max_length=2048)
    scan_type = models.CharField(
        max_length=16, choices=ScanType.choices, default=ScanType.FREE
    )
    status = models.CharField(
        max_length=16, choices=ScanStatus.choices, default=ScanStatus.PENDING
    )
    phase = models.CharField(
        max_length=16, choices=ScanPhase.choices, default=ScanPhase.QUEUED
    )
    progress_percent = models.PositiveSmallIntegerField(default=0)

    max_pages = models.PositiveIntegerField(default=10)
    pages_discovered = models.PositiveIntegerField(default=0)
    pages_crawled = models.PositiveIntegerField(default=0)
    pages_failed = models.PositiveIntegerField(default=0)

    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True, default="")

    contact_email = models.EmailField(blank=True, default="")
    requested_ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "created_at"])]

    def __str__(self) -> str:
        return f"Scan {self.id} ({self.status})"


class CrawledPage(models.Model):
    scan = models.ForeignKey(Scan, on_delete=models.CASCADE, related_name="pages")
    url = models.URLField(max_length=2048)
    final_url = models.URLField(max_length=2048, blank=True, default="")
    canonical_url = models.URLField(max_length=2048, blank=True, default="")
    status_code = models.PositiveSmallIntegerField(default=0)

    title = models.CharField(max_length=1024, blank=True, default="")
    meta_description = models.TextField(blank=True, default="")
    h1 = models.CharField(max_length=1024, blank=True, default="")

    word_count = models.PositiveIntegerField(default=0)
    internal_links_count = models.PositiveIntegerField(default=0)
    external_links_count = models.PositiveIntegerField(default=0)

    has_noindex = models.BooleanField(default=False)
    has_nofollow = models.BooleanField(default=False)

    response_time_ms = models.PositiveIntegerField(default=0)
    content_hash = models.CharField(max_length=64, blank=True, default="")

    schema_types = models.JSONField(default=list, blank=True)
    extracted_text = models.TextField(blank=True, default="")

    error = models.CharField(max_length=512, blank=True, default="")
    crawled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("scan", "url")
        indexes = [models.Index(fields=["scan", "status_code"])]


class Severity(models.TextChoices):
    INFO = "info", "Info"
    LOW = "low", "Low"
    MEDIUM = "medium", "Medium"
    HIGH = "high", "High"
    CRITICAL = "critical", "Critical"


# Sort order from "most urgent" to "least urgent" — used wherever findings are
# ranked (free report, future detail views, dashboards).
SEVERITY_RANK: dict[str, int] = {
    Severity.CRITICAL: 0,
    Severity.HIGH: 1,
    Severity.MEDIUM: 2,
    Severity.LOW: 3,
    Severity.INFO: 4,
}


class TechnicalFinding(models.Model):
    scan = models.ForeignKey(Scan, on_delete=models.CASCADE, related_name="findings")
    page = models.ForeignKey(
        CrawledPage, on_delete=models.CASCADE, null=True, blank=True, related_name="findings"
    )
    category = models.CharField(max_length=64)
    severity = models.CharField(max_length=16, choices=Severity.choices, default=Severity.LOW)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    recommendation = models.TextField(blank=True, default="")
    evidence = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["scan", "severity"])]

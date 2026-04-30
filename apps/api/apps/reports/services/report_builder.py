from __future__ import annotations

from apps.scans.models import Scan

from ..models import Report, ReportVisibility


def build_free_report(scan: Scan) -> Report:
    """Create or refresh the public free-tier Report shell for a scan."""
    report, _ = Report.objects.update_or_create(
        scan=scan,
        defaults={
            "visibility": ReportVisibility.FREE,
            "public_share_token": Report.generate_token(),
        },
    )
    return report

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.scans.models import Scan, ScanStatus

from .serializers import FreeReportSerializer


class FreeReportView(APIView):
    """Public free-tier view of a report. Available as soon as the scan finishes."""

    def get(self, request, scan_id):
        try:
            scan = Scan.objects.select_related("project", "analysis").get(id=scan_id)
        except Scan.DoesNotExist:
            return Response({"error": "Scan not found"}, status=status.HTTP_404_NOT_FOUND)

        if scan.status not in (ScanStatus.COMPLETED, ScanStatus.PARTIAL):
            return Response(
                {
                    "scan_id": str(scan.id),
                    "status": scan.status,
                    "phase": scan.phase,
                    "progress_percent": scan.progress_percent,
                    "ready": False,
                    "message": "Scan is not ready yet.",
                },
                status=status.HTTP_202_ACCEPTED,
            )

        return Response(FreeReportSerializer.from_scan(scan))

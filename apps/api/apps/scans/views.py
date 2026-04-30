import logging

from django.conf import settings
from rest_framework import status
from rest_framework.generics import RetrieveAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.http import client_ip
from apps.crawler.services.url_utils import (
    UrlValidationError,
    extract_registered_domain,
    normalize_url,
)
from apps.projects.models import Project

from .models import Scan, ScanType
from .serializers import ScanCreateSerializer, ScanSerializer
from .tasks import run_scan

logger = logging.getLogger(__name__)


class ScanCreateView(APIView):
    """Create a Scan from a single URL and dispatch the async crawl/analyze task."""

    def post(self, request):
        serializer = ScanCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            normalized = normalize_url(serializer.validated_data["url"])
        except UrlValidationError as exc:
            return Response(
                {"error": str(exc), "code": "invalid_url"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        domain = extract_registered_domain(normalized)
        scan_type = serializer.validated_data.get("scan_type", "free")

        max_pages = (
            settings.CRAWLER_FREE_MAX_PAGES
            if scan_type == ScanType.FREE
            else settings.CRAWLER_PAID_MAX_PAGES
        )

        project, _ = Project.objects.get_or_create(
            normalized_domain=domain,
            defaults={"name": domain, "domain": domain},
        )

        scan = Scan.objects.create(
            project=project,
            seed_url=normalized,
            scan_type=scan_type,
            max_pages=max_pages,
            contact_email=serializer.validated_data.get("contact_email", ""),
            requested_ip=client_ip(request),
        )

        run_scan.delay(str(scan.id))

        logger.info("Scan dispatched id=%s url=%s type=%s", scan.id, normalized, scan_type)
        return Response(ScanSerializer(scan).data, status=status.HTTP_201_CREATED)


class ScanDetailView(RetrieveAPIView):
    queryset = Scan.objects.select_related("project").all()
    serializer_class = ScanSerializer
    lookup_field = "id"

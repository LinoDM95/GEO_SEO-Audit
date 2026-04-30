"""HTTP request helpers shared across views."""
from __future__ import annotations

from typing import Optional

from rest_framework.request import Request


def client_ip(request: Request) -> Optional[str]:
    """Best-effort extraction of the client IP from a Django/DRF request.

    Honors X-Forwarded-For (first hop) when present, falling back to REMOTE_ADDR.
    Returns None if neither header is set.
    """
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip() or None
    return request.META.get("REMOTE_ADDR")

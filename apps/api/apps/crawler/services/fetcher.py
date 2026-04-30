from __future__ import annotations

import logging
import time
from dataclasses import dataclass

import httpx
from django.conf import settings

from .url_utils import UrlValidationError, normalize_url

logger = logging.getLogger(__name__)


@dataclass
class FetchResult:
    ok: bool
    status_code: int | None
    final_url: str
    html: str
    response_time_ms: int
    content_type: str = ""
    error: str = ""


def fetch_html(url: str) -> FetchResult:
    """Fetch a URL with strict size, timeout and redirect limits, re-validating
    the final URL against SSRF rules in case of redirects."""
    start = time.monotonic()
    try:
        with httpx.Client(
            timeout=settings.CRAWLER_REQUEST_TIMEOUT,
            follow_redirects=True,
            max_redirects=5,
            headers={"User-Agent": settings.CRAWLER_USER_AGENT},
        ) as client:
            response = client.get(url)
        elapsed_ms = int((time.monotonic() - start) * 1000)
    except httpx.HTTPError as exc:
        elapsed_ms = int((time.monotonic() - start) * 1000)
        return FetchResult(
            ok=False, status_code=None, final_url=url, html="",
            response_time_ms=elapsed_ms, error=f"http_error: {exc}",
        )

    final_url = str(response.url)
    try:
        normalize_url(final_url)
    except UrlValidationError as exc:
        return FetchResult(
            ok=False, status_code=response.status_code, final_url=final_url, html="",
            response_time_ms=elapsed_ms, error=f"ssrf_block: {exc}",
        )

    content_type = response.headers.get("content-type", "")
    if "html" not in content_type.lower() and "xml" not in content_type.lower():
        return FetchResult(
            ok=False, status_code=response.status_code, final_url=final_url, html="",
            response_time_ms=elapsed_ms, content_type=content_type,
            error=f"unsupported_content_type: {content_type}",
        )

    if len(response.content) > settings.CRAWLER_MAX_RESPONSE_BYTES:
        return FetchResult(
            ok=False, status_code=response.status_code, final_url=final_url, html="",
            response_time_ms=elapsed_ms, content_type=content_type,
            error="response_too_large",
        )

    if response.status_code >= 400:
        return FetchResult(
            ok=False, status_code=response.status_code, final_url=final_url, html="",
            response_time_ms=elapsed_ms, content_type=content_type,
            error=f"status_{response.status_code}",
        )

    return FetchResult(
        ok=True, status_code=response.status_code, final_url=final_url,
        html=response.text, response_time_ms=elapsed_ms, content_type=content_type,
    )

from __future__ import annotations

import logging
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

import httpx
from django.conf import settings

logger = logging.getLogger(__name__)

REQUEST_TIMEOUT = 15
MAX_SITEMAP_BYTES = 5_000_000
MAX_URLS = 500


def discover_sitemap_urls(seed_url: str, robots_sitemaps: list[str] | None = None) -> list[str]:
    """Look for sitemaps from robots.txt and the conventional location.

    Returns a list of unique URLs (cap at MAX_URLS) referenced by the sitemap(s).
    Recurses one level for sitemap indexes.
    """
    candidates = list(robots_sitemaps or [])
    parsed = urlparse(seed_url)
    candidates.append(f"{parsed.scheme}://{parsed.netloc}/sitemap.xml")

    seen: set[str] = set()
    urls: list[str] = []

    headers = {"User-Agent": settings.CRAWLER_USER_AGENT}
    with httpx.Client(timeout=REQUEST_TIMEOUT, follow_redirects=True, headers=headers) as client:
        for sitemap_url in candidates:
            if sitemap_url in seen:
                continue
            seen.add(sitemap_url)
            try:
                response = client.get(sitemap_url)
                if response.status_code != 200 or not response.content:
                    continue
                if len(response.content) > MAX_SITEMAP_BYTES:
                    continue
                parsed_urls, child_sitemaps = _parse_sitemap(response.content)
                urls.extend(parsed_urls)
                for child in child_sitemaps:
                    if child in seen or len(urls) >= MAX_URLS:
                        continue
                    seen.add(child)
                    try:
                        child_resp = client.get(child)
                    except httpx.HTTPError:
                        continue
                    if child_resp.status_code != 200:
                        continue
                    child_urls, _ = _parse_sitemap(child_resp.content)
                    urls.extend(child_urls)
                    if len(urls) >= MAX_URLS:
                        break
            except httpx.HTTPError as exc:
                logger.info("sitemap fetch failed url=%s err=%s", sitemap_url, exc)
                continue

    deduped: list[str] = []
    seen_urls: set[str] = set()
    for u in urls:
        if u not in seen_urls:
            seen_urls.add(u)
            deduped.append(u)
            if len(deduped) >= MAX_URLS:
                break
    return deduped


def _parse_sitemap(xml_bytes: bytes) -> tuple[list[str], list[str]]:
    """Return (page_urls, child_sitemap_urls)."""
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return [], []

    tag = root.tag.lower()
    page_urls: list[str] = []
    child_sitemaps: list[str] = []
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}

    if tag.endswith("sitemapindex"):
        for sitemap_el in root.findall("sm:sitemap", ns) or root.findall("sitemap"):
            loc = sitemap_el.find("sm:loc", ns) or sitemap_el.find("loc")
            if loc is not None and loc.text:
                child_sitemaps.append(loc.text.strip())
    elif tag.endswith("urlset"):
        for url_el in root.findall("sm:url", ns) or root.findall("url"):
            loc = url_el.find("sm:loc", ns) or url_el.find("loc")
            if loc is not None and loc.text:
                page_urls.append(loc.text.strip())

    return page_urls, child_sitemaps

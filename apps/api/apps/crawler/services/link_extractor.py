from __future__ import annotations

from urllib.parse import urldefrag, urlparse

from .url_utils import same_registered_domain


SKIP_EXTENSIONS = (
    ".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp", ".ico",
    ".css", ".js", ".mjs", ".map",
    ".woff", ".woff2", ".ttf", ".eot",
    ".pdf", ".zip", ".rar", ".7z", ".tar", ".gz",
    ".mp4", ".mp3", ".mov", ".avi",
)


def extract_internal_links(
    base_url: str, links: list[str], seed_url: str
) -> tuple[list[str], list[str]]:
    """Split absolute hrefs into (internal, external) lists.

    Internal = same registered domain as seed_url.
    External = different registered domain.
    Drops asset URLs and fragments.
    """
    internal: list[str] = []
    external: list[str] = []
    internal_seen: set[str] = set()
    external_seen: set[str] = set()

    for href in links:
        clean, _ = urldefrag(href)
        if not clean:
            continue
        parsed = urlparse(clean)
        if parsed.scheme not in {"http", "https"}:
            continue
        if parsed.path.lower().endswith(SKIP_EXTENSIONS):
            continue

        if same_registered_domain(clean, seed_url):
            if clean not in internal_seen:
                internal_seen.add(clean)
                internal.append(clean)
        else:
            if clean not in external_seen:
                external_seen.add(clean)
                external.append(clean)

    return internal, external

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from urllib.parse import urljoin

from bs4 import BeautifulSoup

WHITESPACE_RE = re.compile(r"\s+")


@dataclass
class ParsedPage:
    title: str = ""
    meta_description: str = ""
    h1: str = ""
    canonical_url: str = ""
    has_noindex: bool = False
    has_nofollow: bool = False
    schema_types: list[str] = field(default_factory=list)
    text: str = ""
    word_count: int = 0
    links: list[str] = field(default_factory=list)
    h_tag_counts: dict[str, int] = field(default_factory=dict)
    has_faq: bool = False
    has_about: bool = False
    has_contact: bool = False
    has_organization_schema: bool = False
    has_localbusiness_schema: bool = False
    open_graph: dict[str, str] = field(default_factory=dict)
    content_hash: str = ""


def parse_page(base_url: str, html: str) -> ParsedPage:
    soup = BeautifulSoup(html, "lxml")
    page = ParsedPage()

    if soup.title and soup.title.string:
        page.title = WHITESPACE_RE.sub(" ", soup.title.string).strip()

    desc = soup.find("meta", attrs={"name": "description"})
    if desc and desc.get("content"):
        page.meta_description = WHITESPACE_RE.sub(" ", desc["content"]).strip()

    h1 = soup.find("h1")
    if h1:
        page.h1 = WHITESPACE_RE.sub(" ", h1.get_text(" ")).strip()

    canonical = soup.find("link", rel="canonical")
    if canonical and canonical.get("href"):
        page.canonical_url = urljoin(base_url, canonical["href"])

    robots_meta = soup.find("meta", attrs={"name": "robots"})
    if robots_meta and robots_meta.get("content"):
        content = robots_meta["content"].lower()
        page.has_noindex = "noindex" in content
        page.has_nofollow = "nofollow" in content

    page.h_tag_counts = {f"h{i}": len(soup.find_all(f"h{i}")) for i in range(1, 7)}

    for og in soup.find_all("meta", attrs={"property": True}):
        prop = og.get("property", "")
        if prop.startswith("og:") and og.get("content"):
            page.open_graph[prop] = og["content"][:512]

    for el in soup(["script", "style", "noscript", "svg"]):
        el.decompose()
    raw_text = soup.get_text(" ", strip=True)
    page.text = WHITESPACE_RE.sub(" ", raw_text).strip()
    page.word_count = len([w for w in page.text.split() if w])

    page.content_hash = hashlib.sha256(page.text.encode("utf-8", errors="ignore")).hexdigest()

    schema_types: set[str] = set()
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        if not script.string:
            continue
        try:
            data = json.loads(script.string)
        except (json.JSONDecodeError, ValueError):
            continue
        for item in _iter_schema_items(data):
            t = item.get("@type")
            if isinstance(t, str):
                schema_types.add(t)
            elif isinstance(t, list):
                for x in t:
                    if isinstance(x, str):
                        schema_types.add(x)
    page.schema_types = sorted(schema_types)
    page.has_organization_schema = "Organization" in schema_types
    page.has_localbusiness_schema = "LocalBusiness" in schema_types

    text_lower = page.text.lower()
    page.has_faq = "FAQPage" in schema_types or any(
        kw in text_lower for kw in ("häufige fragen", "frequently asked", " faq ")
    )
    page.has_about = any(
        kw in text_lower
        for kw in ("über uns", "about us", "unser team", "wer wir sind", "about-us")
    )
    page.has_contact = any(
        kw in text_lower for kw in ("kontakt", "contact us", "impressum")
    )

    links: list[str] = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        absolute = urljoin(base_url, href)
        links.append(absolute)
    page.links = links

    return page


def _iter_schema_items(data):
    if isinstance(data, dict):
        yield data
        graph = data.get("@graph")
        if isinstance(graph, list):
            for item in graph:
                yield from _iter_schema_items(item)
    elif isinstance(data, list):
        for item in data:
            yield from _iter_schema_items(item)

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
from django.conf import settings

logger = logging.getLogger(__name__)

REQUEST_TIMEOUT = 10


@dataclass
class RobotsPolicy:
    robots_url: str
    user_agent: str
    parser: RobotFileParser
    sitemap_urls: list[str] = field(default_factory=list)
    raw: str = ""

    def can_fetch(self, url: str) -> bool:
        try:
            return self.parser.can_fetch(self.user_agent, url)
        except Exception:  # noqa: BLE001
            return True

    def is_user_agent_disallowed(self, ua: str, url: str) -> bool:
        try:
            return not self.parser.can_fetch(ua, url)
        except Exception:  # noqa: BLE001
            return False


def load_robots(seed_url: str, user_agent: str | None = None) -> RobotsPolicy:
    parsed = urlparse(seed_url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    ua = user_agent or settings.CRAWLER_USER_AGENT
    parser = RobotFileParser()
    parser.set_url(robots_url)
    raw = ""
    sitemap_urls: list[str] = []

    try:
        with httpx.Client(
            timeout=REQUEST_TIMEOUT,
            follow_redirects=True,
            headers={"User-Agent": ua},
        ) as client:
            response = client.get(robots_url)
            if response.status_code == 200 and response.text:
                raw = response.text
                parser.parse(raw.splitlines())
                for line in raw.splitlines():
                    if line.lower().startswith("sitemap:"):
                        candidate = line.split(":", 1)[1].strip()
                        if candidate:
                            sitemap_urls.append(urljoin(robots_url, candidate))
            else:
                parser.parse([])
    except httpx.HTTPError as exc:
        logger.info("robots.txt not reachable url=%s error=%s", robots_url, exc)
        parser.parse([])

    return RobotsPolicy(
        robots_url=robots_url,
        user_agent=ua,
        parser=parser,
        sitemap_urls=sitemap_urls,
        raw=raw,
    )

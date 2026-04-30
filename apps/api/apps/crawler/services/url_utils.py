from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse, urlunparse

import tldextract

ALLOWED_SCHEMES = {"http", "https"}
DEFAULT_PORTS = {"http": 80, "https": 443}


class UrlValidationError(ValueError):
    """Raised when a URL fails validation or SSRF checks."""


def normalize_url(raw: str) -> str:
    """Validate, sanitize and normalize a user-provided URL.

    Accepts bare hostnames (`example.com`) and prepends `https://`.
    Rejects non-http(s) schemes, loopback / private / link-local IPs,
    URLs with credentials, and unresolvable hosts.
    """
    if not raw or not isinstance(raw, str):
        raise UrlValidationError("URL is required")

    candidate = raw.strip()
    if "://" not in candidate:
        candidate = f"https://{candidate}"

    parsed = urlparse(candidate)
    scheme = (parsed.scheme or "").lower()
    if scheme not in ALLOWED_SCHEMES:
        raise UrlValidationError(f"Only http(s) URLs are allowed (got '{scheme}')")
    if parsed.username or parsed.password:
        raise UrlValidationError("URLs with credentials are not allowed")
    host = (parsed.hostname or "").lower()
    if not host:
        raise UrlValidationError("URL has no host")

    _check_ssrf(host)

    netloc = host
    if parsed.port and parsed.port != DEFAULT_PORTS.get(scheme):
        netloc = f"{host}:{parsed.port}"

    path = parsed.path or "/"
    return urlunparse((scheme, netloc, path, "", parsed.query, ""))


def _check_ssrf(host: str) -> None:
    """Block obvious SSRF attempts (loopback, private, link-local, multicast)."""
    if host in {"localhost", "ip6-localhost", "ip6-loopback"}:
        raise UrlValidationError("Loopback hosts are not allowed")

    try:
        ip = ipaddress.ip_address(host)
        ips: list[ipaddress._BaseAddress] = [ip]
    except ValueError:
        try:
            infos = socket.getaddrinfo(host, None)
        except socket.gaierror as exc:
            raise UrlValidationError(f"Host '{host}' could not be resolved") from exc
        ips = []
        for info in infos:
            try:
                ips.append(ipaddress.ip_address(info[4][0]))
            except ValueError:
                continue
        if not ips:
            raise UrlValidationError(f"Host '{host}' did not resolve to any IP")

    for ip in ips:
        if (
            ip.is_loopback
            or ip.is_private
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
        ):
            raise UrlValidationError(
                f"Host resolves to a non-public address ({ip}); refusing to crawl"
            )


def extract_registered_domain(url: str) -> str:
    extracted = tldextract.extract(url)
    if extracted.domain and extracted.suffix:
        return f"{extracted.domain}.{extracted.suffix}".lower()
    return (urlparse(url).hostname or "").lower()


def same_registered_domain(url_a: str, url_b: str) -> bool:
    return extract_registered_domain(url_a) == extract_registered_domain(url_b)

import pytest

from apps.crawler.services.url_utils import (
    UrlValidationError,
    extract_registered_domain,
    normalize_url,
    same_registered_domain,
)


class TestNormalizeUrl:
    def test_prepends_https_for_bare_host(self):
        assert normalize_url("example.com").startswith("https://example.com")

    def test_lowercases_host(self):
        assert "example.com" in normalize_url("https://EXAMPLE.COM/Foo")

    def test_strips_default_port(self):
        assert normalize_url("https://example.com:443/x") == "https://example.com/x"

    def test_keeps_non_default_port(self):
        assert "example.com:8443" in normalize_url("https://example.com:8443/")

    def test_preserves_path_and_query(self):
        assert normalize_url("https://example.com/a?b=c") == "https://example.com/a?b=c"

    @pytest.mark.parametrize(
        "url",
        [
            "ftp://example.com",
            "javascript:alert(1)",
            "file:///etc/passwd",
            "http://user:pass@example.com",
            "",
        ],
    )
    def test_rejects_invalid_schemes_and_creds(self, url):
        with pytest.raises(UrlValidationError):
            normalize_url(url)

    @pytest.mark.parametrize(
        "host",
        [
            "http://localhost",
            "http://127.0.0.1",
            "http://10.0.0.1",
            "http://192.168.1.1",
            "http://169.254.169.254",
            "http://[::1]",
        ],
    )
    def test_blocks_ssrf_targets(self, host):
        with pytest.raises(UrlValidationError):
            normalize_url(host)


class TestRegisteredDomain:
    def test_extracts_domain(self):
        assert extract_registered_domain("https://www.example.co.uk/foo") == "example.co.uk"

    def test_same_registered_domain(self):
        assert same_registered_domain(
            "https://www.example.com/a", "https://blog.example.com/b"
        )
        assert not same_registered_domain(
            "https://example.com", "https://other.com"
        )

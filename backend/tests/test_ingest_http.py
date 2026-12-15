import httpx
import pytest

from lens.ingest.http import BlockedURL, require_public


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1:6333/collections",
        "http://localhost:5432/",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/feed.xml",
        "http://[::1]/",
        "file:///etc/passwd",
    ],
)
def test_blocks_non_public_targets(url: str) -> None:
    with pytest.raises(BlockedURL):
        require_public(httpx.Request("GET", url))


def test_blocked_url_is_an_http_error_callers_already_catch() -> None:
    assert issubclass(BlockedURL, httpx.HTTPError)


def test_allows_public_ip() -> None:
    require_public(httpx.Request("GET", "https://8.8.8.8/feed.xml"))

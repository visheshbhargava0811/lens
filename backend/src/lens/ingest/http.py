"""Shared HTTP client for fetching public feeds. Identifies itself honestly; never spoofs a browser."""

import ipaddress
import socket

import httpx

from lens.core.settings import get_settings

TIMEOUT = httpx.Timeout(20.0, connect=10.0)


class BlockedURL(httpx.RequestError):
    """A URL that resolves to a non-public address (SSRF guard)."""


def user_agent() -> str:
    return get_settings().ingest_user_agent


def require_public(request: httpx.Request) -> None:
    """Feeds, sitemap children, article pages and redirects come from outlets' content, so a
    hostile or compromised feed could point us at Postgres, Redis, Qdrant or cloud metadata.
    Runs before every request, redirects included."""
    url = request.url
    if url.scheme not in ("http", "https") or not url.host:
        raise BlockedURL(f"blocked scheme: {url.scheme}", request=request)
    try:
        infos = socket.getaddrinfo(url.host, url.port or (443 if url.scheme == "https" else 80))
    except socket.gaierror:
        return  # unresolvable: let the real connect fail as usual
    for info in infos:
        if not ipaddress.ip_address(info[4][0]).is_global:
            # ponytail: checks DNS before connect, so DNS rebinding can slip past; pin the resolved IP if that matters
            raise BlockedURL(f"blocked non-public address for {url.host}", request=request)


def make_client() -> httpx.Client:
    return httpx.Client(
        headers={"User-Agent": user_agent(), "Accept-Language": "en-IN,hi-IN;q=0.9"},
        timeout=TIMEOUT,
        follow_redirects=True,
        event_hooks={"request": [require_public]},
    )

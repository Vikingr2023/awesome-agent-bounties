"""Tests for SSRF fix — non-destructive proof, no real network calls.

All upstream HTTP calls are mocked; tests run against the ASGI app in-process.
"""
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient


def make_fake_resp(status_code, content=b"", headers=None, encoding="utf-8"):
    return type(
        "R",
        (),
        {"status_code": status_code, "headers": headers or {}, "content": content, "encoding": encoding},
    )()


@pytest.mark.asyncio
async def test_fetch_blocks_localhost():
    """SSRF: localhost should be rejected."""
    from app_fixed import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r = await client.post("/fetch", json={"url": "http://127.0.0.1:8000/admin"})
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_fetch_blocks_private_ip():
    """SSRF: private range IPs should be rejected."""
    from app_fixed import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r = await client.post("/fetch", json={"url": "http://192.168.1.1/config"})
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_fetch_blocks_metadata_ip():
    """SSRF: cloud metadata endpoint should be rejected."""
    from app_fixed import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r = await client.post("/fetch", json={"url": "http://169.254.169.254/latest/meta-data/"})
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_fetch_blocks_redirect_bypass():
    """SSRF: redirect to private IP must not be followed."""
    from app_fixed import app

    with patch("httpx.AsyncClient.get", new=AsyncMock(return_value=make_fake_resp(302, headers={"location": "http://127.0.0.1:8000/admin"}))):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            r = await client.post(
                "/fetch",
                json={"url": "http://httpbin.org/redirect-to?url=http://127.0.0.1:8000/admin"},
            )
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_fetch_blocks_file_scheme():
    """SSRF: non-http schemes (file://) should be rejected."""
    from app_fixed import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r = await client.post("/fetch", json={"url": "file:///etc/passwd"})
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_fetch_allows_public_url():
    """Sanity: a public URL is allowed and fetched (mocked, no real network)."""
    from app_fixed import app

    with patch("httpx.AsyncClient.get", new=AsyncMock(return_value=make_fake_resp(200, content=b"hello public"))):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            r = await client.post("/fetch", json={"url": "https://httpbin.org/get"})
    assert r.status_code == 200
    assert r.json()["body"] == "hello public"

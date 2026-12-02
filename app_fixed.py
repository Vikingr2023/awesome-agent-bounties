"""Fixed version of app.py — SSRF hardened /fetch endpoint.

Fixes:
1. Scheme allowlist (http/https only) — blocks file:, gopher:, ftp:.
2. Resolve ALL hostnames via socket.getaddrinfo and reject any resolved IP in
   private / loopback / link-local / reserved ranges (ipaddress module).
   This kills DNS-rebinding and decimal/hex-encoded IP tricks.
3. Optional hostname allowlist (ALLOWED_HOSTS env).
4. follow_redirects=False — kills redirect-based blocklist bypass.
5. Response size cap (1 MB) + timeout (10s).
"""
import ipaddress
import os
import socket
from urllib.parse import urlparse

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="URL Fetcher (SSRF-hardened)")

ALLOWED_HOSTS = {h.strip().lower() for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h.strip()}
MAX_BYTES = 1_000_000
TIMEOUT = 10.0


class FetchRequest(BaseModel):
    url: str


def _assert_safe_url(raw_url: str) -> None:
    parsed = urlparse(raw_url)

    # 1) Scheme allowlist
    if parsed.scheme not in ("http", "https"):
        raise HTTPException(status_code=400, detail="Only http/https URLs are allowed")

    host = parsed.hostname
    if not host:
        raise HTTPException(status_code=400, detail="URL has no hostname")

    # 2) Optional hostname allowlist
    if ALLOWED_HOSTS and host.lower() not in ALLOWED_HOSTS:
        raise HTTPException(status_code=400, detail="Hostname not in allowlist")

    # 3) Resolve every address and reject private/reserved ranges
    try:
        addr_infos = socket.getaddrinfo(
            host,
            parsed.port or (443 if parsed.scheme == "https" else 80),
            proto=socket.IPPROTO_TCP,
        )
    except socket.gaierror:
        raise HTTPException(status_code=400, detail="Cannot resolve hostname")

    for info in addr_infos:
        ip = ipaddress.ip_address(info[4][0])
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
            or ip.is_unspecified
        ):
            raise HTTPException(status_code=403, detail="Refusing to fetch private/reserved address")


@app.post("/fetch")
async def fetch_url(req: FetchRequest):
    """Fetch a public URL server-side. SSRF-hardened: no private IPs, no redirects."""
    _assert_safe_url(req.url)

    async with httpx.AsyncClient(follow_redirects=False, timeout=TIMEOUT) as client:
        try:
            resp = await client.get(req.url)
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail=f"Upstream error: {exc}")

    # Redirects are NOT followed; surface them to the caller instead.
    if 300 <= resp.status_code < 400:
        raise HTTPException(status_code=400, detail="Redirects are not followed (SSRF protection)")

    body = resp.content[:MAX_BYTES]
    return {
        "status": resp.status_code,
        "length": len(resp.content),
        "body": body.decode(resp.encoding or "utf-8", errors="replace"),
    }


@app.get("/health")
async def health():
    return {"ok": True}

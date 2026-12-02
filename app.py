"""FastAPI app with SSRF vulnerability for bounty fix."""
from fastapi import FastAPI, HTTPException
import httpx
import socket
import ipaddress
from typing import Optional

app = FastAPI(title="SSRF Vulnerable App", version="0.1.0")


def is_private_ip(host: str) -> bool:
    """Check if host resolves to private/internal IP."""
    try:
        # Try direct IP
        ip = ipaddress.ip_address(host)
        return ip.is_private or ip.is_loopback or ip.is_link_local
    except ValueError:
        pass
    # DNS resolve
    try:
        addr_info = socket.getaddrinfo(host, None, socket.AF_INET)
        for info in addr_info:
            ip_str = info[4][0]
            ip = ipaddress.ip_address(ip_str)
            if ip.is_private or ip.is_loopback or ip.is_link_local:
                return True
        return False
    except Exception:
        return True  # fail-safe: block on resolution error


@app.get("/fetch")
async def fetch_url(url: str):
    """Fetch URL — VULNERABLE: no SSRF protection."""
    # BUG: No validation of URL scheme, no private IP check,
    # follows redirects blindly
    async with httpx.AsyncClient(follow_redirects=True) as client:
        resp = await client.get(url, timeout=5.0)
    return {"status": resp.status_code, "content": resp.text[:500]}


@app.post("/webhook")
async def handle_webhook(callback_url: str):
    """Send webhook — VULNERABLE: accepts any URL without validation."""
    # BUG: No scheme restriction, no IP validation
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            callback_url,
            json={"event": "test", "timestamp": "2024-01-01T00:00:00Z"},
            timeout=5.0
        )
    return {"webhook_status": resp.status_code}


@app.get("/proxy/{path}")
async def proxy_request(path: str):
    """Proxy to internal path — VULNERABLE: path traversal possible."""
    # BUG: allows accessing internal services via path manipulation
    target = f"http://localhost:8000/{path}"
    async with httpx.AsyncClient() as client:
        resp = await client.get(target, timeout=5.0)
    return {"proxied": resp.json()}

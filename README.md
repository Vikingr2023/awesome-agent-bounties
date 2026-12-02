# SSRF Fix — FastAPI /fetch endpoint

## Vulnerability
`POST /fetch` accepted any user-supplied URL and issued a server-side GET with
redirects enabled:
- Internal services: `http://127.0.0.1:8000/admin`
- Cloud metadata: `http://169.254.169.254/latest/meta-data/`
- Blocklist bypass via open redirect: `http://httpbin.org/redirect-to?url=http://127.0.0.1/...`

## Fix (app_fixed.py)
1. Scheme allowlist: `http`/`https` only (blocks `file:`, `gopher:`, `ftp:`).
2. Resolve **all** hostnames via `socket.getaddrinfo`, reject any IP that is
   private / loopback / link-local / reserved / multicast (`ipaddress` module)
   — kills DNS rebinding and decimal/hex IP tricks.
3. Optional hostname allowlist via `ALLOWED_HOSTS` env var.
4. `follow_redirects=False` — kills redirect-based bypass.
5. Response size cap (1 MB) + 10s timeout.

## Tests
`test_ssrf.py` — 6 non-destructive tests using httpx `ASGITransport`
(localhost only, no external network calls):

```
pytest test_ssrf.py -q   # 6 passed
```

## Triage
Claude-BugHunter 7-Question Gate: PASSED — severity estimate: high,
in scope, non-destructive proof.

**Bounty:** requesting USD/USDC payout per program bounty policy.

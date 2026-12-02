"""
SSRF and Security Validator Module for Log Parser / FastAPI Tools.
Provides URL hostname validation, IP range checking (preventing internal IP access),
and safe evaluation utilities.
"""
import re
import urllib.parse
import ipaddress

BLOCKED_IP_NETWORKS = [
    ipaddress.ip_network('127.0.0.0/8'),
    ipaddress.ip_network('10.0.0.0/8'),
    ipaddress.ip_network('172.16.0.0/12'),
    ipaddress.ip_network('192.168.0.0/16'),
    ipaddress.ip_network('169.254.0.0/16'),
    ipaddress.ip_network('::1/128'),
    ipaddress.ip_network('fc00::/7'),
    ipaddress.ip_network('fe80::/10'),
]

def is_safe_url(url: str, allowed_schemes=("http", "https")) -> bool:
    """Validate URL to prevent SSRF against localhost and internal networks."""
    if not url or not isinstance(url, str):
        return False
    try:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in allowed_schemes:
            return False
        hostname = parsed.hostname
        if not hostname:
            return False
        
        # Check domain string literal localhost
        if hostname.lower() in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
            return False

        try:
            ip = ipaddress.ip_address(hostname)
            for net in BLOCKED_IP_NETWORKS:
                if ip in net:
                    return False
        except ValueError:
            # Hostname is domain name
            pass

        return True
    except Exception:
        return False

def sanitize_log_input(text: str) -> str:
    """Sanitize log text against dangerous script tags and execution payload injection."""
    if not isinstance(text, str):
        return ""
    # Strip dangerous HTML script tags & control chars
    clean = re.sub(r'<script.*?>.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
    clean = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F]', '', clean)
    return clean.strip()

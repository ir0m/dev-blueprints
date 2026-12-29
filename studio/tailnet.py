"""Owner-only reverse proxy mode for Tailscale Serve on a dedicated loopback port."""
import json
import re
import subprocess
from email.header import decode_header, make_header


def owner(status: dict, port: int) -> tuple[str, str]:
    node = status["Self"]
    dns = node["DNSName"].lower().rstrip(".")
    login = status["User"][str(node["UserID"])]["LoginName"]
    if (not 1 <= port <= 65535 or not re.fullmatch(r"[a-z0-9.-]+\.ts\.net", dns)
            or not login or node.get("Tags") or status.get("BackendState") != "Running"):
        raise ValueError("本人のアカウントで Tailscale に接続してください")
    return (dns if port == 443 else f"{dns}:{port}", login)


def discover(port):
    status = subprocess.check_output(["tailscale", "status", "--json"], timeout=8)
    return owner(json.loads(status), port)


def origin(headers, port, tailnet):
    hosts = headers.get_all("Host", [])
    if len(hosts) != 1:
        return None
    host = hosts[0].lower()
    local = (f"localhost:{port}", f"127.0.0.1:{port}")
    if tailnet is None:
        if "Tailscale-User-Login" in headers or "X-Forwarded-For" in headers:
            return None
        return "http://" + host if host in local else None
    authority, login = tailnet
    # Serve may preserve Host or pass the local backend authority. In both
    # cases require the owner for every request, even static resources.
    if host not in (*local, authority):
        return None
    identities = headers.get_all("Tailscale-User-Login", [])
    if len(identities) != 1:
        return None
    try:
        identity = str(make_header(decode_header(identities[0])))
    except (ValueError, LookupError, UnicodeError):
        return None
    return "https://" + authority if identity == login else None

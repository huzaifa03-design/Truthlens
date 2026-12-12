import ipaddress
import socket
from urllib.parse import urlparse


BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "ip6-localhost",
    "ip6-loopback",
    "metadata.google.internal",
    "169.254.169.254",
}

BLOCKED_SUFFIXES = (".local", ".internal", ".localhost", ".lan", ".home", ".arpa")


def is_ip_unsafe(ip_str: str) -> bool:
    """Return True if IP address is private, loopback, link-local, reserved, or multicast."""
    try:
        ip_obj = ipaddress.ip_address(ip_str.split("%")[0])
    except ValueError:
        return True
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def validate_public_url(url: str, resolve_dns: bool = False) -> tuple[bool, str]:
    """Validate URL format and guard against SSRF targets (localhost, private IPs, internal hostnames)."""
    if not url or len(url) > 2048:
        return False, "URL is empty or exceeds maximum length of 2048 characters."

    candidate = url.strip()
    if not candidate.lower().startswith(("http://", "https://")):
        return False, "Only http:// and https:// URLs are supported."

    parsed = urlparse(candidate)
    hostname = (parsed.hostname or "").strip().lower()
    if not hostname:
        return False, "URL does not contain a valid hostname."

    if hostname in BLOCKED_HOSTNAMES or any(hostname.endswith(sfx) for sfx in BLOCKED_SUFFIXES):
        return False, f"Blocked internal or local hostname: {hostname}"

    # Direct IP literal check
    try:
        ipaddress.ip_address(hostname.strip("[]"))
        if is_ip_unsafe(hostname.strip("[]")):
            return False, f"Blocked private/local/reserved IP address: {hostname}"
    except ValueError:
        pass

    # Optional DNS resolution check before outbound reputation API calls
    if resolve_dns:
        try:
            infos = socket.getaddrinfo(hostname, None)
            for info in infos:
                addr = info[4][0]
                if is_ip_unsafe(addr):
                    return False, f"Hostname resolves to restricted IP range ({addr})."
        except socket.gaierror:
            # Unresolvable domain is allowed for offline feature analysis, just not outbound fetching
            pass

    return True, "OK"

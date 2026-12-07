"""Block server-side requests to private / internal addresses (SSRF protection for link preview)."""
import asyncio
import ipaddress
import socket
from urllib.parse import urlparse


class BlockedURL(Exception):
    pass


def _is_public(ip_str: str) -> bool:
    ip = ipaddress.ip_address(ip_str)
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_global


async def assert_public_url(url: str) -> None:
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise BlockedURL("Only http(s) links are supported")
    if parts.port not in (None, 80, 443):
        raise BlockedURL("That link can't be fetched")
    host = parts.hostname
    try:
        ipaddress.ip_address(host)
        addrs = [host]
    except ValueError:
        try:
            infos = await asyncio.get_running_loop().getaddrinfo(host, parts.port or 443, type=socket.SOCK_STREAM)
        except socket.gaierror:
            raise BlockedURL("Couldn't find that website")
        addrs = [i[4][0] for i in infos]
    if not addrs or not all(_is_public(a) for a in addrs):
        raise BlockedURL("That link can't be fetched")

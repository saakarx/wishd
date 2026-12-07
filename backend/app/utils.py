import re
import secrets
from datetime import datetime, timezone
from urllib.parse import urlparse

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def oid(value: str) -> ObjectId:
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        raise HTTPException(status_code=404, detail="Not found")


def store_of(url: str | None) -> str | None:
    if not url:
        return None
    host = urlparse(url).hostname or ""
    host = host.lower()
    if host.startswith("www."):
        host = host[4:]
    return host or None


def short_description(text: str | None, limit: int = 100) -> str:
    """Collapse whitespace and trim to at most `limit` characters (word boundary, ellipsis)."""
    t = " ".join((text or "").split())
    if len(t) <= limit:
        return t
    cut = t[: limit - 1]
    if t[limit - 1] != " " and " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" ,.;:-–—") + "…"


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:40] or "wishlist"


def new_slug(name: str) -> str:
    return f"{slugify(name)}-{secrets.token_hex(3)}"


def cdn_url(url: str, width: int, height: int | None = None) -> str:
    """Add Cloudinary delivery transforms; leave other hosts untouched."""
    if "res.cloudinary.com" not in url or "/upload/" not in url:
        return url
    crop = f"c_fill,w_{width}" + (f",h_{height}" if height else "")
    return url.replace("/upload/", f"/upload/{crop},f_auto,q_auto/", 1)


def aware(dt: datetime | None) -> datetime | None:
    if dt is not None and dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt

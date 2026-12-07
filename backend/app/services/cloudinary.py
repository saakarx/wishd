"""Minimal Cloudinary client: signed browser/app uploads, upload-by-URL mirroring, delete."""
import hashlib
import logging

import httpx

from ..config import get_settings
from ..utils import utcnow

log = logging.getLogger("wishd.cloudinary")


def user_folder(user_id: str) -> str:
    return f"wishd/{user_id}"


def sign(params: dict) -> str:
    """Cloudinary signature: sha1 of 'k=v&k=v' (sorted keys, empty values dropped) + api_secret."""
    secret = get_settings().cloudinary_api_secret
    to_sign = "&".join(f"{k}={params[k]}" for k in sorted(params) if params[k] not in (None, ""))
    return hashlib.sha1((to_sign + secret).encode()).hexdigest()


def signed_upload_params(user_id: str) -> dict:
    s = get_settings()
    params = {"folder": user_folder(user_id), "timestamp": int(utcnow().timestamp())}
    return {
        **params,
        "signature": sign(params),
        "api_key": s.cloudinary_api_key,
        "cloud_name": s.cloudinary_cloud_name,
        "upload_url": f"https://api.cloudinary.com/v1_1/{s.cloudinary_cloud_name}/image/upload",
    }


def is_cloudinary_url(url: str) -> bool:
    s = get_settings()
    return bool(s.cloudinary_cloud_name) and url.startswith(f"https://res.cloudinary.com/{s.cloudinary_cloud_name}/")


async def upload_from_url(url: str, user_id: str) -> dict | None:
    """Ask Cloudinary to fetch a remote image into the user's folder. Returns {url, public_id} or None."""
    s = get_settings()
    if not s.cloudinary_ready:
        return None
    params = {"folder": user_folder(user_id), "timestamp": int(utcnow().timestamp())}
    data = {**params, "file": url, "api_key": s.cloudinary_api_key, "signature": sign(params)}
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.post(f"https://api.cloudinary.com/v1_1/{s.cloudinary_cloud_name}/image/upload", data=data)
        if r.status_code != 200:
            log.warning("cloudinary mirror failed: %s %s", r.status_code, r.text[:200])
            return None
        j = r.json()
        return {"url": j["secure_url"], "public_id": j["public_id"]}
    except (httpx.HTTPError, KeyError, ValueError) as e:
        log.warning("cloudinary mirror error: %s", e)
        return None


async def destroy_many(public_ids: list[str]) -> None:
    s = get_settings()
    if not s.cloudinary_ready or not public_ids:
        return
    async with httpx.AsyncClient(timeout=15) as client:
        for pid in public_ids:
            params = {"public_id": pid, "timestamp": int(utcnow().timestamp())}
            data = {**params, "api_key": s.cloudinary_api_key, "signature": sign(params)}
            try:
                await client.post(f"https://api.cloudinary.com/v1_1/{s.cloudinary_cloud_name}/image/destroy", data=data)
            except httpx.HTTPError as e:
                log.warning("cloudinary destroy failed for %s: %s", pid, e)

"""Verify Google / Apple identity tokens (RS256 JWTs signed with the provider's published keys)."""
import hashlib

import jwt
from fastapi import HTTPException
from fastapi.concurrency import run_in_threadpool
from jwt import PyJWKClient

from ..config import get_settings

GOOGLE_JWKS = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUERS = ("https://accounts.google.com", "accounts.google.com")
APPLE_JWKS = "https://appleid.apple.com/auth/keys"
APPLE_ISSUER = "https://appleid.apple.com"

_jwk_clients: dict[str, PyJWKClient] = {}


def _jwk_client(url: str) -> PyJWKClient:
    if url not in _jwk_clients:
        _jwk_clients[url] = PyJWKClient(url, cache_keys=True, lifespan=3600, timeout=8)
    return _jwk_clients[url]


def _verify(token: str, jwks_url: str, issuers: tuple[str, ...], audiences: list[str]) -> dict:
    if not audiences:
        raise HTTPException(status_code=503, detail="Sign-in is not configured on the server")
    try:
        key = _jwk_client(jwks_url).get_signing_key_from_jwt(token).key
        claims = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            audience=audiences,
            options={"require": ["exp", "iss", "aud", "sub"]},
        )
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Sign-in token rejected")
    if claims.get("iss") not in issuers:
        raise HTTPException(status_code=401, detail="Sign-in token rejected")
    return claims


async def verify_google(id_token: str) -> dict:
    return await run_in_threadpool(_verify, id_token, GOOGLE_JWKS, GOOGLE_ISSUERS, get_settings().google_ids)


async def verify_apple(identity_token: str, nonce: str | None = None) -> dict:
    claims = await run_in_threadpool(_verify, identity_token, APPLE_JWKS, (APPLE_ISSUER,), get_settings().apple_ids)
    if nonce:
        hashed = hashlib.sha256(nonce.encode()).hexdigest()
        if claims.get("nonce") not in (nonce, hashed):
            raise HTTPException(status_code=401, detail="Sign-in token rejected")
    return claims

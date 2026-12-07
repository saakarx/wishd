from datetime import timedelta

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .config import get_settings
from .db import get_db
from .utils import oid, utcnow

bearer = HTTPBearer(auto_error=False)


def make_token(user_id: str, typ: str) -> str:
    s = get_settings()
    ttl = timedelta(minutes=s.access_ttl_minutes) if typ == "access" else timedelta(days=s.refresh_ttl_days)
    now = utcnow()
    return jwt.encode({"sub": user_id, "typ": typ, "iat": now, "exp": now + ttl}, s.jwt_secret, algorithm="HS256")


def decode_token(token: str, typ: str) -> dict:
    try:
        claims = jwt.decode(token, get_settings().jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    if claims.get("typ") != typ:
        raise HTTPException(status_code=401, detail="Wrong token type")
    return claims


async def current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer), db=Depends(get_db)) -> dict:
    if not creds:
        raise HTTPException(status_code=401, detail="Not authenticated")
    claims = decode_token(creds.credentials, "access")
    try:
        user = await db.users.find_one({"_id": oid(claims["sub"])})
    except HTTPException:
        user = None
    if not user:
        raise HTTPException(status_code=401, detail="Account not found")
    return user

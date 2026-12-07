import re

from fastapi import APIRouter, Depends

from ..currencies import COUNTRIES, currency_for_country
from ..db import get_db
from ..schemas import AppleIn, GoogleIn, RefreshIn
from ..security import decode_token, make_token
from ..serializers import ser_user
from ..services.oidc import verify_apple, verify_google
from ..utils import oid, utcnow

router = APIRouter(prefix="/auth", tags=["auth"])


def _country(c: str | None) -> str | None:
    return c.upper() if c and re.match(r"^[A-Za-z]{2}$", c) else None


async def login_or_create(db, *, provider: str, sub: str, email, name, avatar, country) -> dict:
    user = await db.users.find_one({"provider": provider, "provider_sub": sub})
    is_new = user is None
    if is_new:
        cc = _country(country)
        user = {
            "provider": provider,
            "provider_sub": sub,
            "email": email,
            "name": name,
            "avatar": avatar,
            "country": cc,
            "currency": currency_for_country(cc),  # auto-detected from the phone's region
            "theme": "dark",
            "accent": "#C6F432",
            "created_at": utcnow(),
        }
        user["_id"] = (await db.users.insert_one(user)).inserted_id
    else:
        fill = {k: v for k, v in (("name", name), ("avatar", avatar), ("email", email)) if v and not user.get(k)}
        if fill:
            await db.users.update_one({"_id": user["_id"]}, {"$set": fill})
            user.update(fill)
    uid = str(user["_id"])
    return {
        "access_token": make_token(uid, "access"),
        "refresh_token": make_token(uid, "refresh"),
        "is_new": is_new,
        "user": ser_user(user),
    }


@router.post("/google")
async def google_login(body: GoogleIn, db=Depends(get_db)):
    c = await verify_google(body.id_token)
    return await login_or_create(db, provider="google", sub=c["sub"], email=c.get("email"), name=c.get("name"),
                                 avatar=c.get("picture"), country=body.country)


@router.post("/apple")
async def apple_login(body: AppleIn, db=Depends(get_db)):
    c = await verify_apple(body.identity_token, body.nonce)
    return await login_or_create(db, provider="apple", sub=c["sub"], email=c.get("email"), name=body.name,
                                 avatar=None, country=body.country)


@router.post("/refresh")
async def refresh(body: RefreshIn, db=Depends(get_db)):
    claims = decode_token(body.refresh_token, "refresh")
    user = await db.users.find_one({"_id": oid(claims["sub"])})
    if not user:
        from fastapi import HTTPException

        raise HTTPException(status_code=401, detail="Account not found")
    uid = str(user["_id"])
    return {"access_token": make_token(uid, "access"), "refresh_token": make_token(uid, "refresh")}


# re-exported for the config endpoint
SUPPORTED_COUNTRIES = COUNTRIES

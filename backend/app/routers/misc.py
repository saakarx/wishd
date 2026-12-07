from fastapi import APIRouter, Depends, HTTPException

from ..config import get_settings
from ..currencies import COUNTRIES, CURRENCIES
from ..db import get_db
from ..ratelimit import hit
from ..schemas import LinkIn
from ..security import current_user
from ..services import cloudinary
from ..services.link_preview import PreviewError, fetch_preview
from ..services.rates import get_rates

router = APIRouter(tags=["misc"])


@router.get("/config/currencies")
async def currencies():
    return {
        "currencies": [{"code": c, **v} for c, v in CURRENCIES.items()],
        "countries": [{"code": c, "name": n, "currency": cur} for c, (n, cur) in COUNTRIES.items()],
    }


@router.get("/currency/rates")
async def rates(db=Depends(get_db)):
    return await get_rates(db)


@router.post("/uploads/sign")
async def sign_upload(user=Depends(current_user)):
    if not get_settings().cloudinary_ready:
        raise HTTPException(status_code=503, detail="Photo storage isn't configured on the server")
    hit(f"sign:{user['_id']}", 60, 600)
    return cloudinary.signed_upload_params(str(user["_id"]))


@router.post("/links/preview")
async def link_preview(body: LinkIn, user=Depends(current_user)):
    hit(f"preview:{user['_id']}", 20, 60)
    try:
        return await fetch_preview(body.url)
    except PreviewError as e:
        raise HTTPException(status_code=422, detail=str(e))

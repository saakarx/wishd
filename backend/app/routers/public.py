import html
import secrets

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse

from ..config import get_settings
from ..db import get_db
from ..ratelimit import hit
from ..schemas import ReserveIn
from ..utils import cdn_url, oid

router = APIRouter(tags=["public"])


async def _public_board(db, slug: str) -> dict:
    b = await db.boards.find_one({"slug": slug, "public": True})
    if not b:
        raise HTTPException(status_code=404, detail="This wishlist isn't public (or doesn't exist)")
    return b


@router.get("/public/boards/{slug}")
async def public_board(slug: str, db=Depends(get_db)):
    b = await _public_board(db, slug)
    owner = await db.users.find_one({"_id": b["user_id"]}, {"name": 1})
    first_name = ((owner or {}).get("name") or "").split(" ")[0] or None
    gift = bool(b.get("gift_mode"))
    items = await db.items.find({"board_id": b["_id"], "status": "wishlist"}).sort([("position", 1), ("_id", 1)]).to_list(500)
    return {
        "board": {"name": b["name"], "emoji": b.get("emoji"), "gift_mode": gift, "owner_first_name": first_name,
                  "item_count": len(items)},
        "items": [
            {
                "id": str(i["_id"]),
                "title": i["title"],
                "price": i.get("price"),
                "url": i.get("url"),
                "store": i.get("store"),
                "description": i.get("description"),
                "images": [{"url": im["url"]} for im in i.get("images", [])],
                "reserved": bool(i.get("reserved_token")) if gift else None,
            }
            for i in items
        ],
    }


async def _gift_item(db, item_id: str) -> dict:
    it = await db.items.find_one({"_id": oid(item_id)})
    if not it:
        raise HTTPException(status_code=404, detail="Not found")
    b = await db.boards.find_one({"_id": it["board_id"], "public": True, "gift_mode": True})
    if not b:
        raise HTTPException(status_code=404, detail="Not found")
    return it


@router.post("/public/items/{item_id}/reserve")
async def reserve(item_id: str, db=Depends(get_db)):
    hit(f"reserve:{item_id}", 10, 600)
    it = await _gift_item(db, item_id)
    token = secrets.token_urlsafe(16)
    res = await db.items.update_one({"_id": it["_id"], "reserved_token": None}, {"$set": {"reserved_token": token}})
    if res.modified_count == 0:
        raise HTTPException(status_code=409, detail="Someone already picked this one")
    return {"reserved": True, "token": token}


@router.post("/public/items/{item_id}/unreserve")
async def unreserve(item_id: str, body: ReserveIn, db=Depends(get_db)):
    it = await _gift_item(db, item_id)
    if not body.token:
        raise HTTPException(status_code=400, detail="Missing token")
    res = await db.items.update_one({"_id": it["_id"], "reserved_token": body.token}, {"$set": {"reserved_token": None}})
    if res.modified_count == 0:
        raise HTTPException(status_code=403, detail="That isn't your reservation")
    return {"reserved": False}


@router.get("/s/{slug}", response_class=HTMLResponse)
async def share_page(slug: str, db=Depends(get_db)):
    """Tiny HTML page with Open Graph tags so WhatsApp / Instagram show a rich preview, then sends people to the web app."""
    b = await _public_board(db, slug)
    first = await db.items.find_one({"board_id": b["_id"], "status": "wishlist", "images.0": {"$exists": True}})
    img = cdn_url(first["images"][0]["url"], 1200, 630) if first else ""
    count = await db.items.count_documents({"board_id": b["_id"], "status": "wishlist"})
    target = f"{get_settings().public_web_url.rstrip('/')}/b/{slug}"
    e = html.escape
    title = f"{b['name']} · wishd."
    desc = f"{count} item{'s' if count != 1 else ''} on this wishlist. Open it to see what's on it."
    og_img = f'<meta property="og:image" content="{e(img, quote=True)}">' if img else ""
    return HTMLResponse(
        f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{e(title)}</title>'
        f'<meta property="og:title" content="{e(title, quote=True)}"><meta property="og:description" content="{e(desc, quote=True)}">'
        f'<meta property="og:type" content="website"><meta property="og:url" content="{e(target, quote=True)}">{og_img}'
        f'<meta name="twitter:card" content="summary_large_image">'
        f'<meta http-equiv="refresh" content="0;url={e(target, quote=True)}"></head>'
        f'<body><a href="{e(target, quote=True)}">Open this wishlist</a></body></html>'
    )

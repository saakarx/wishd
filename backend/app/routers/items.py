import re

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response

from ..db import get_db
from ..schemas import BoughtIn, ItemCreate, ItemPatch, ReorderIn
from ..security import current_user
from ..serializers import ser_item
from ..services import cloudinary
from ..utils import oid, short_description, store_of, utcnow
from .boards import get_owned_board

router = APIRouter(tags=["items"])


def _clean_images(images, user_id: str) -> list[dict]:
    """Keep public_id only for files inside this user's own Cloudinary folder."""
    out = []
    own = cloudinary.user_folder(user_id) + "/"
    for im in images:
        d = im.model_dump() if hasattr(im, "model_dump") else dict(im)
        pid = d.get("public_id")
        out.append({"url": d["url"], "public_id": pid if pid and pid.startswith(own) else None})
    return out


async def mirror_images(db, item_id, user_id: str) -> None:
    """Copy hot-linked store images into Cloudinary so they never break."""
    item = await db.items.find_one({"_id": item_id})
    if not item:
        return
    changed, imgs = False, []
    for im in item.get("images", []):
        if im.get("public_id") or cloudinary.is_cloudinary_url(im["url"]):
            imgs.append(im)
            continue
        up = await cloudinary.upload_from_url(im["url"], user_id)
        if up:
            imgs.append(up)
            changed = True
        else:
            imgs.append(im)
    if changed:
        await db.items.update_one({"_id": item_id}, {"$set": {"images": imgs}})


async def get_owned_item(db, user, item_id: str) -> dict:
    it = await db.items.find_one({"_id": oid(item_id), "user_id": user["_id"]})
    if not it:
        raise HTTPException(status_code=404, detail="Item not found")
    return it


@router.get("/boards/{board_id}/items")
async def board_items(board_id: str, status: str = "wishlist", user=Depends(current_user), db=Depends(get_db)):
    b = await get_owned_board(db, user, board_id)
    if status not in ("wishlist", "bought"):
        raise HTTPException(status_code=400, detail="status must be wishlist or bought")
    cur = db.items.find({"board_id": b["_id"], "user_id": user["_id"], "status": status}).sort([("position", 1), ("_id", 1)])
    return [ser_item(i) for i in await cur.to_list(2000)]


@router.get("/items")
async def search_items(
    q: str | None = Query(None, max_length=100),
    status: str = "wishlist",
    store: str | None = None,
    priority: str | None = None,
    user=Depends(current_user),
    db=Depends(get_db),
):
    flt: dict = {"user_id": user["_id"], "status": status}
    if store:
        flt["store"] = store.lower()
    if priority in ("must", "want", "maybe"):
        flt["priority"] = priority
    if q and q.strip():
        rx = {"$regex": re.escape(q.strip()), "$options": "i"}
        flt["$or"] = [{"title": rx}, {"notes": rx}, {"store": rx}, {"description": rx}]
    cur = db.items.find(flt).sort([("updated_at", -1)])
    return [ser_item(i) for i in await cur.to_list(200)]


@router.post("/items", status_code=201)
async def create_item(body: ItemCreate, background: BackgroundTasks, user=Depends(current_user), db=Depends(get_db)):
    board = await get_owned_board(db, user, body.board_id)
    if await db.items.count_documents({"user_id": user["_id"]}) >= 5000:
        raise HTTPException(status_code=400, detail="Item limit reached")
    last = await db.items.find({"board_id": board["_id"]}).sort("position", -1).limit(1).to_list(1)
    now = utcnow()
    doc = {
        "user_id": user["_id"],
        "board_id": board["_id"],
        "title": body.title.strip(),
        "price": body.price.model_dump() if body.price else None,
        "url": body.url,
        "store": store_of(body.url),
        "description": short_description(body.description) or None,
        "images": _clean_images(body.images, str(user["_id"])),
        "priority": body.priority,
        "notes": (body.notes or "").strip() or None,
        "status": "wishlist",
        "bought_at": None,
        "position": (last[0]["position"] + 1) if last else 0,
        "reserved_token": None,
        "created_at": now,
        "updated_at": now,
    }
    doc["_id"] = (await db.items.insert_one(doc)).inserted_id
    background.add_task(mirror_images, db, doc["_id"], str(user["_id"]))
    return ser_item(doc)


@router.get("/items/{item_id}")
async def get_item(item_id: str, user=Depends(current_user), db=Depends(get_db)):
    return ser_item(await get_owned_item(db, user, item_id))


@router.patch("/items/{item_id}")
async def patch_item(item_id: str, body: ItemPatch, background: BackgroundTasks, user=Depends(current_user), db=Depends(get_db)):
    it = await get_owned_item(db, user, item_id)
    raw = body.model_dump(exclude_unset=True)
    changes: dict = {}
    for k, v in raw.items():
        if k == "board_id":
            if v:
                changes["board_id"] = (await get_owned_board(db, user, v))["_id"]
        elif k == "title":
            if v:
                changes["title"] = v.strip()
        elif k == "description":
            changes["description"] = short_description(v) or None
        elif k == "images":
            changes["images"] = _clean_images(body.images or [], str(user["_id"]))
        elif k == "url":
            changes["url"], changes["store"] = v, store_of(v)
        elif k == "notes":
            changes["notes"] = (v or "").strip() or None
        elif k == "priority":
            if v:
                changes["priority"] = v
        else:  # price (may be null to clear)
            changes[k] = v
    changes["updated_at"] = utcnow()
    old_ids = {i["public_id"] for i in it.get("images", []) if i.get("public_id")}
    await db.items.update_one({"_id": it["_id"]}, {"$set": changes})
    it.update(changes)
    if "images" in changes:
        kept = {i["public_id"] for i in changes["images"] if i.get("public_id")}
        background.add_task(cloudinary.destroy_many, sorted(old_ids - kept))
        background.add_task(mirror_images, db, it["_id"], str(user["_id"]))
    return ser_item(it)


@router.post("/items/{item_id}/bought")
async def mark_bought(item_id: str, body: BoughtIn, user=Depends(current_user), db=Depends(get_db)):
    it = await get_owned_item(db, user, item_id)
    changes = {"status": "bought", "bought_at": utcnow()} if body.bought else {"status": "wishlist", "bought_at": None}
    changes["updated_at"] = utcnow()
    await db.items.update_one({"_id": it["_id"]}, {"$set": changes})
    it.update(changes)
    return ser_item(it)


@router.post("/boards/{board_id}/items/reorder", status_code=204)
async def reorder_items(board_id: str, body: ReorderIn, user=Depends(current_user), db=Depends(get_db)):
    b = await get_owned_board(db, user, board_id)
    for pos, iid in enumerate(body.ids):
        await db.items.update_one({"_id": oid(iid), "board_id": b["_id"], "user_id": user["_id"]}, {"$set": {"position": pos}})
    return Response(status_code=204)


@router.delete("/items/{item_id}", status_code=204)
async def delete_item(item_id: str, background: BackgroundTasks, user=Depends(current_user), db=Depends(get_db)):
    it = await get_owned_item(db, user, item_id)
    await db.items.delete_one({"_id": it["_id"]})
    background.add_task(cloudinary.destroy_many, [i["public_id"] for i in it.get("images", []) if i.get("public_id")])
    return Response(status_code=204)

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response

from ..db import get_db
from ..schemas import BoardCreate, BoardPatch, ReorderIn
from ..security import current_user
from ..serializers import ser_board
from ..services import cloudinary
from ..utils import new_slug, oid, utcnow

router = APIRouter(prefix="/boards", tags=["boards"])


async def board_stats(db, user_id) -> dict:
    stats: dict = {}
    cursor = db.items.find(
        {"user_id": user_id}, {"board_id": 1, "status": 1, "price": 1, "images": 1, "position": 1}
    ).sort([("position", 1), ("_id", 1)])
    async for it in cursor:
        st = stats.setdefault(it["board_id"], {"item_count": 0, "bought_count": 0, "totals": {}, "previews": []})
        if it.get("status") == "bought":
            st["bought_count"] += 1
            continue
        st["item_count"] += 1
        p = it.get("price")
        if p and p.get("currency"):
            st["totals"][p["currency"]] = round(st["totals"].get(p["currency"], 0) + p["amount"], 2)
        imgs = it.get("images") or []
        if imgs and len(st["previews"]) < 4:
            st["previews"].append(imgs[0]["url"])
    return stats


async def get_owned_board(db, user, board_id: str) -> dict:
    b = await db.boards.find_one({"_id": oid(board_id), "user_id": user["_id"]})
    if not b:
        raise HTTPException(status_code=404, detail="Board not found")
    return b


@router.get("")
async def list_boards(user=Depends(current_user), db=Depends(get_db)):
    boards = await db.boards.find({"user_id": user["_id"]}).sort([("position", 1), ("_id", 1)]).to_list(500)
    stats = await board_stats(db, user["_id"])
    return [ser_board(b, stats.get(b["_id"])) for b in boards]


@router.post("", status_code=201)
async def create_board(body: BoardCreate, user=Depends(current_user), db=Depends(get_db)):
    if await db.boards.count_documents({"user_id": user["_id"]}) >= 200:
        raise HTTPException(status_code=400, detail="Board limit reached")
    last = await db.boards.find({"user_id": user["_id"]}).sort("position", -1).limit(1).to_list(1)
    now = utcnow()
    doc = {"user_id": user["_id"], "name": body.name.strip(), "emoji": body.emoji, "position": (last[0]["position"] + 1) if last else 0,
           "public": False, "gift_mode": False, "slug": None, "created_at": now, "updated_at": now}
    doc["_id"] = (await db.boards.insert_one(doc)).inserted_id
    return ser_board(doc)


@router.post("/reorder", status_code=204)
async def reorder_boards(body: ReorderIn, user=Depends(current_user), db=Depends(get_db)):
    for pos, bid in enumerate(body.ids):
        await db.boards.update_one({"_id": oid(bid), "user_id": user["_id"]}, {"$set": {"position": pos}})
    return Response(status_code=204)


@router.get("/{board_id}")
async def get_board(board_id: str, user=Depends(current_user), db=Depends(get_db)):
    b = await get_owned_board(db, user, board_id)
    stats = await board_stats(db, user["_id"])
    return ser_board(b, stats.get(b["_id"]))


@router.patch("/{board_id}")
async def patch_board(board_id: str, body: BoardPatch, user=Depends(current_user), db=Depends(get_db)):
    b = await get_owned_board(db, user, board_id)
    changes = body.model_dump(exclude_unset=True, exclude_none=True)
    if "name" in changes:
        changes["name"] = changes["name"].strip()
    if changes.get("public") and not b.get("slug"):
        changes["slug"] = new_slug(changes.get("name", b["name"]))
    if changes.get("gift_mode") and not (changes.get("public") or b.get("public")):
        raise HTTPException(status_code=400, detail="Turn on the public link first")
    if changes.get("public") is False:
        changes["gift_mode"] = False
    changes["updated_at"] = utcnow()
    await db.boards.update_one({"_id": b["_id"]}, {"$set": changes})
    b.update(changes)
    stats = await board_stats(db, user["_id"])
    return ser_board(b, stats.get(b["_id"]))


@router.delete("/{board_id}", status_code=204)
async def delete_board(board_id: str, background: BackgroundTasks, user=Depends(current_user), db=Depends(get_db)):
    b = await get_owned_board(db, user, board_id)
    ids: list[str] = []
    async for it in db.items.find({"board_id": b["_id"]}, {"images": 1}):
        ids += [i["public_id"] for i in it.get("images", []) if i.get("public_id")]
    await db.items.delete_many({"board_id": b["_id"], "user_id": user["_id"]})
    await db.boards.delete_one({"_id": b["_id"]})
    background.add_task(cloudinary.destroy_many, ids)
    return Response(status_code=204)

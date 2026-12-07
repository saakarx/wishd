from fastapi import APIRouter, BackgroundTasks, Depends, Response

from ..db import get_db
from ..schemas import MePatch
from ..security import current_user
from ..serializers import ser_user
from ..services import cloudinary

router = APIRouter(prefix="/me", tags=["me"])


@router.get("")
async def get_me(user=Depends(current_user)):
    return ser_user(user)


@router.patch("")
async def patch_me(body: MePatch, user=Depends(current_user), db=Depends(get_db)):
    changes = body.model_dump(exclude_unset=True, exclude_none=True)
    if changes:
        await db.users.update_one({"_id": user["_id"]}, {"$set": changes})
        user.update(changes)
    return ser_user(user)


@router.delete("", status_code=204)
async def delete_me(background: BackgroundTasks, user=Depends(current_user), db=Depends(get_db)):
    """Permanently delete the account and everything in it (required by the App Store)."""
    ids: list[str] = []
    async for it in db.items.find({"user_id": user["_id"]}, {"images": 1}):
        ids += [i["public_id"] for i in it.get("images", []) if i.get("public_id")]
    await db.items.delete_many({"user_id": user["_id"]})
    await db.boards.delete_many({"user_id": user["_id"]})
    await db.users.delete_one({"_id": user["_id"]})
    background.add_task(cloudinary.destroy_many, ids)
    return Response(status_code=204)

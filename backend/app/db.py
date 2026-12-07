from fastapi import Request
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from .config import get_settings


def connect() -> tuple[AsyncIOMotorClient, AsyncIOMotorDatabase]:
    s = get_settings()
    client = AsyncIOMotorClient(s.mongodb_uri, tz_aware=True)
    return client, client[s.mongodb_db]


async def ensure_indexes(db) -> None:
    await db.users.create_index([("provider", 1), ("provider_sub", 1)], unique=True)
    await db.boards.create_index([("user_id", 1), ("position", 1)])
    await db.boards.create_index("slug", unique=True, sparse=True)
    await db.items.create_index([("user_id", 1), ("board_id", 1), ("position", 1)])
    await db.items.create_index([("user_id", 1), ("status", 1)])


def get_db(request: Request):
    return request.app.state.db

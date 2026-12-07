import os

os.environ.setdefault("JWT_SECRET", "test-secret-test-secret-test-secret-1234")

import httpx
import pytest_asyncio
from mongomock_motor import AsyncMongoMockClient

from app.main import app
from app.security import make_token
from app.utils import utcnow


@pytest_asyncio.fixture
async def db():
    d = AsyncMongoMockClient()["test"]
    app.state.db = d
    return d


@pytest_asyncio.fixture
async def client(db):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def make_user(db, name="Aanya Sharma", currency="INR", sub="g-1"):
    doc = {"provider": "google", "provider_sub": sub, "name": name, "email": f"{sub}@x.com", "country": "IN",
           "currency": currency, "theme": "dark", "accent": "#C6F432", "created_at": utcnow()}
    doc["_id"] = (await db.users.insert_one(doc)).inserted_id
    return doc, {"Authorization": f"Bearer {make_token(str(doc['_id']), 'access')}"}


@pytest_asyncio.fixture
async def auth(db):
    return await make_user(db)

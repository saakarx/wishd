from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .db import connect, ensure_indexes
from .routers import auth, boards, items, me, misc, public


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = get_settings()
    if s.env != "dev" and (s.jwt_secret in ("change-me", "") or len(s.jwt_secret) < 16):
        raise RuntimeError("Set a long random JWT_SECRET before running outside dev")
    client = None
    if not hasattr(app.state, "db"):
        client, app.state.db = connect()
    await ensure_indexes(app.state.db)
    yield
    if client:
        client.close()


app = FastAPI(title="wishd API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (auth.router, me.router, boards.router, items.router, misc.router, public.router):
    app.include_router(r)


@app.get("/health")
async def health():
    return {"ok": True}

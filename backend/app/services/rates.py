"""Exchange rates (base USD), cached in Mongo for 12h with a static fallback."""
import asyncio
import logging
from datetime import timedelta

import httpx

from ..config import get_settings
from ..currencies import CURRENCIES, FALLBACK_RATES
from ..utils import aware, utcnow

log = logging.getLogger("wishd.rates")
TTL = timedelta(hours=12)
_lock = asyncio.Lock()


async def get_rates(db) -> dict:
    doc = await db.rates.find_one({"_id": "latest"})
    if doc and utcnow() - aware(doc["fetched_at"]) < TTL:
        return _out(doc)
    async with _lock:
        doc = await db.rates.find_one({"_id": "latest"})
        if doc and utcnow() - aware(doc["fetched_at"]) < TTL:
            return _out(doc)
        try:
            async with httpx.AsyncClient(timeout=6) as client:
                r = await client.get(get_settings().exchange_api_url)
            r.raise_for_status()
            raw = r.json().get("rates", {})
            rates = {c: float(raw[c]) for c in CURRENCIES if c in raw}
            if "USD" not in rates or len(rates) < 5:
                raise ValueError("unexpected rates payload")
            doc = {"_id": "latest", "base": "USD", "rates": rates, "fetched_at": utcnow()}
            await db.rates.replace_one({"_id": "latest"}, doc, upsert=True)
            return _out(doc)
        except (httpx.HTTPError, ValueError, KeyError) as e:
            log.warning("rates refresh failed: %s", e)
            if doc:
                return _out(doc)  # stale is better than nothing
            return {"base": "USD", "rates": FALLBACK_RATES, "fetched_at": None, "approximate": True}


def _out(doc: dict) -> dict:
    return {"base": "USD", "rates": doc["rates"], "fetched_at": aware(doc["fetched_at"]), "approximate": False}

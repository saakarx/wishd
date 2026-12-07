import pytest

from app.routers import misc
from tests.conftest import make_user


async def test_requires_auth(client):
    assert (await client.get("/boards")).status_code == 401
    assert (await client.get("/me")).status_code == 401


@pytest.mark.parametrize(
    "country,currency",
    [("IN", "INR"), ("US", "USD"), ("GB", "GBP"), ("AU", "AUD"), ("DE", "EUR"), ("IT", "EUR"), ("FR", "EUR"),
     ("ES", "EUR"), ("AE", "AED"), ("CN", "CNY"), ("CA", "CAD"), ("jp", "USD"), (None, "USD")],
)
async def test_first_login_picks_currency_from_country(client, monkeypatch, country, currency):
    async def fake(_):
        return {"sub": f"sub-{country}", "email": "a@b.com", "name": "Aanya", "picture": None}

    monkeypatch.setattr("app.routers.auth.verify_google", fake)
    r = await client.post("/auth/google", json={"id_token": "x", "country": country})
    assert r.status_code == 200
    body = r.json()
    assert body["is_new"] is True and body["user"]["currency"] == currency
    again = (await client.post("/auth/google", json={"id_token": "x", "country": "US"})).json()
    assert again["is_new"] is False and again["user"]["currency"] == currency  # never overwritten


async def test_apple_login_and_refresh(client, monkeypatch):
    async def fake(_, nonce=None):
        return {"sub": "apple-1", "email": "x@privaterelay.appleid.com"}

    monkeypatch.setattr("app.routers.auth.verify_apple", fake)
    r = (await client.post("/auth/apple", json={"identity_token": "t", "name": "Rohan K", "country": "GB"})).json()
    assert r["user"]["name"] == "Rohan K" and r["user"]["currency"] == "GBP"
    new = await client.post("/auth/refresh", json={"refresh_token": r["refresh_token"]})
    assert new.status_code == 200
    # an access token must not work as a refresh token and vice versa
    assert (await client.post("/auth/refresh", json={"refresh_token": r["access_token"]})).status_code == 401
    assert (await client.get("/me", headers={"Authorization": f"Bearer {r['refresh_token']}"})).status_code == 401


async def test_profile_currency_theme_accent(client, auth):
    _, h = auth
    ok = await client.patch("/me", json={"currency": "eur", "theme": "system", "accent": "#FF4FA3", "country": "fr"}, headers=h)
    assert ok.status_code == 200
    j = ok.json()
    assert (j["currency"], j["theme"], j["accent"], j["country"]) == ("EUR", "system", "#FF4FA3", "FR")
    assert (await client.patch("/me", json={"currency": "XXX"}, headers=h)).status_code == 422
    assert (await client.patch("/me", json={"accent": "red"}, headers=h)).status_code == 422
    assert (await client.patch("/me", json={"theme": "neon"}, headers=h)).status_code == 422


async def _board(client, h, name="Tech"):
    r = await client.post("/boards", json={"name": name}, headers=h)
    assert r.status_code == 201
    return r.json()


async def test_board_and_item_lifecycle(client, auth):
    user, h = auth
    b = await _board(client, h)
    own = f"wishd/{user['_id']}/abc"
    long_desc = "Over-ear wireless headphones with adaptive noise cancelling, forty hours of battery and fast USB-C charging."
    r = await client.post(
        "/items",
        json={"board_id": b["id"], "title": " Headphones ", "price": {"amount": 8999, "currency": "inr"},
              "url": "https://www.flipkart.com/p/1", "description": long_desc,
              "images": [{"url": "https://res.cloudinary.com/x/image/upload/v1/a.jpg", "public_id": own},
                         {"url": "https://res.cloudinary.com/x/image/upload/v1/b.jpg", "public_id": "wishd/someone-else/b"}],
              "priority": "must"},
        headers=h,
    )
    assert r.status_code == 201, r.text
    it = r.json()
    assert it["title"] == "Headphones" and it["store"] == "flipkart.com" and it["price"]["currency"] == "INR"
    assert len(it["description"]) <= 100
    assert it["images"][0]["public_id"] == own and it["images"][1]["public_id"] is None  # can't claim others' files

    await client.post("/items", json={"board_id": b["id"], "title": "Keyboard", "price": {"amount": 6499, "currency": "INR"}}, headers=h)
    await client.post("/items", json={"board_id": b["id"], "title": "Camera", "price": {"amount": 100, "currency": "USD"}}, headers=h)

    boards = (await client.get("/boards", headers=h)).json()
    assert boards[0]["item_count"] == 3
    assert boards[0]["totals"] == {"INR": 15498.0, "USD": 100.0}
    assert len(boards[0]["previews"]) == 1

    assert len((await client.get("/items", params={"q": "key"}, headers=h)).json()) == 1
    assert len((await client.get("/items", params={"q": "flipkart"}, headers=h)).json()) == 1
    assert len((await client.get("/items", params={"q": ".*"}, headers=h)).json()) == 0  # regex is escaped

    done = (await client.post(f"/items/{it['id']}/bought", json={"bought": True}, headers=h)).json()
    assert done["status"] == "bought" and done["bought_at"]
    assert len((await client.get(f"/boards/{b['id']}/items", headers=h)).json()) == 2
    assert len((await client.get(f"/boards/{b['id']}/items", params={"status": "bought"}, headers=h)).json()) == 1

    b2 = await _board(client, h, "Fits")
    moved = (await client.patch(f"/items/{it['id']}", json={"board_id": b2["id"], "price": None, "priority": "maybe"}, headers=h)).json()
    assert moved["board_id"] == b2["id"] and moved["price"] is None and moved["priority"] == "maybe"

    assert (await client.delete(f"/items/{it['id']}", headers=h)).status_code == 204
    assert (await client.get(f"/items/{it['id']}", headers=h)).status_code == 404
    assert (await client.delete(f"/boards/{b['id']}", headers=h)).status_code == 204
    assert len((await client.get("/boards", headers=h)).json()) == 1


async def test_validation(client, auth):
    _, h = auth
    b = await _board(client, h)
    bad = [
        {"board_id": b["id"], "title": ""},
        {"board_id": b["id"], "title": "x", "price": {"amount": -1, "currency": "INR"}},
        {"board_id": b["id"], "title": "x", "price": {"amount": 1, "currency": "JPY"}},
        {"board_id": b["id"], "title": "x", "url": "javascript:alert(1)"},
        {"board_id": b["id"], "title": "x", "images": [{"url": "file:///etc/passwd"}]},
    ]
    for body in bad:
        assert (await client.post("/items", json=body, headers=h)).status_code == 422, body
    assert (await client.post("/items", json={"board_id": "nope", "title": "x"}, headers=h)).status_code == 404


async def test_users_cannot_touch_each_others_data(client, db, auth):
    _, h1 = auth
    _, h2 = await make_user(db, "Other", sub="g-2")
    b = await _board(client, h1)
    it = (await client.post("/items", json={"board_id": b["id"], "title": "Mine"}, headers=h1)).json()
    assert (await client.get(f"/boards/{b['id']}", headers=h2)).status_code == 404
    assert (await client.get(f"/items/{it['id']}", headers=h2)).status_code == 404
    assert (await client.delete(f"/items/{it['id']}", headers=h2)).status_code == 404
    assert (await client.post("/items", json={"board_id": b["id"], "title": "Sneaky"}, headers=h2)).status_code == 404
    assert (await client.get("/items", headers=h2)).json() == []


async def test_public_share_and_gift_mode(client, auth):
    _, h = auth
    b = await _board(client, h, "Birthday <b>2026</b>")
    it = (await client.post("/items", json={"board_id": b["id"], "title": "Lamp", "price": {"amount": 1899, "currency": "INR"}}, headers=h)).json()

    assert (await client.patch(f"/boards/{b['id']}", json={"gift_mode": True}, headers=h)).status_code == 400
    pub = (await client.patch(f"/boards/{b['id']}", json={"public": True}, headers=h)).json()
    slug = pub["slug"]
    assert pub["share_url"].endswith(f"/s/{slug}")

    page = (await client.get(f"/public/boards/{slug}")).json()
    assert page["board"]["owner_first_name"] == "Aanya" and page["items"][0]["reserved"] is None
    assert "email" not in str(page)

    gift = (await client.patch(f"/boards/{b['id']}", json={"gift_mode": True}, headers=h)).json()
    assert gift["gift_mode"] is True
    assert (await client.get(f"/public/boards/{slug}")).json()["items"][0]["reserved"] is False

    r = await client.post(f"/public/items/{it['id']}/reserve")
    assert r.status_code == 200
    token = r.json()["token"]
    assert (await client.post(f"/public/items/{it['id']}/reserve")).status_code == 409
    assert (await client.get(f"/public/boards/{slug}")).json()["items"][0]["reserved"] is True

    owner_view = (await client.get(f"/items/{it['id']}", headers=h)).json()
    assert "reserved" not in owner_view and token not in str(owner_view)  # owner never learns about it

    assert (await client.post(f"/public/items/{it['id']}/unreserve", json={"token": "wrong"})).status_code == 403
    assert (await client.post(f"/public/items/{it['id']}/unreserve", json={"token": token})).status_code == 200

    html = (await client.get(f"/s/{slug}")).text
    assert "<b>2026</b>" not in html and "&lt;b&gt;2026&lt;/b&gt;" in html and "og:title" in html

    await client.patch(f"/boards/{b['id']}", json={"public": False}, headers=h)
    assert (await client.get(f"/public/boards/{slug}")).status_code == 404
    assert (await client.post(f"/public/items/{it['id']}/reserve")).status_code == 404


async def test_delete_account_removes_everything(client, db, auth):
    user, h = auth
    b = await _board(client, h)
    await client.post("/items", json={"board_id": b["id"], "title": "x"}, headers=h)
    assert (await client.delete("/me", headers=h)).status_code == 204
    assert await db.users.count_documents({}) == 0
    assert await db.boards.count_documents({}) == 0
    assert await db.items.count_documents({}) == 0
    assert (await client.get("/me", headers=h)).status_code == 401


async def test_link_preview_endpoint(client, auth, monkeypatch):
    _, h = auth

    async def fake(url):
        return {"url": url, "store": "flipkart.com", "supported": True, "reason": None, "title": "T", "image": None,
                "description": None, "price": None, "source": "meta"}

    monkeypatch.setattr(misc, "fetch_preview", fake)
    assert (await client.post("/links/preview", json={"url": "flipkart.com/x"}, headers=h)).json()["title"] == "T"
    assert (await client.post("/links/preview", json={"url": "x"})).status_code == 401
    monkeypatch.undo()
    r = await client.post("/links/preview", json={"url": "http://127.0.0.1/admin"}, headers=h)
    assert r.status_code == 422


async def test_config_and_rates(client, monkeypatch):
    cfg = (await client.get("/config/currencies")).json()
    codes = {c["code"] for c in cfg["currencies"]}
    assert {"INR", "USD", "GBP", "EUR", "AUD", "AED", "CNY"} <= codes
    assert {c["code"] for c in cfg["countries"]} >= {"IN", "US", "GB", "AU", "DE", "IT", "FR", "ES", "AE", "CN"}

    from app.config import get_settings

    # nothing listens on port 9 -> the live refresh fails and the static fallback is served
    monkeypatch.setattr(get_settings(), "exchange_api_url", "http://127.0.0.1:9/rates")
    r = (await client.get("/currency/rates")).json()
    assert r["approximate"] is True and r["rates"]["USD"] == 1.0 and "INR" in r["rates"]


async def test_uploads_sign(client, auth, monkeypatch):
    user, h = auth
    assert (await client.post("/uploads/sign", headers=h)).status_code == 503
    from app.config import get_settings

    s = get_settings()
    monkeypatch.setattr(s, "cloudinary_cloud_name", "demo")
    monkeypatch.setattr(s, "cloudinary_api_key", "key")
    monkeypatch.setattr(s, "cloudinary_api_secret", "secret")
    r = (await client.post("/uploads/sign", headers=h)).json()
    assert r["folder"] == f"wishd/{user['_id']}" and r["cloud_name"] == "demo"
    import hashlib

    expect = hashlib.sha1(f"folder={r['folder']}&timestamp={r['timestamp']}secret".encode()).hexdigest()
    assert r["signature"] == expect

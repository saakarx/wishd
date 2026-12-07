from .config import get_settings


def ser_user(u: dict) -> dict:
    return {
        "id": str(u["_id"]),
        "name": u.get("name"),
        "email": u.get("email"),
        "avatar": u.get("avatar"),
        "country": u.get("country"),
        "currency": u.get("currency", "USD"),
        "theme": u.get("theme", "dark"),
        "accent": u.get("accent", "#C6F432"),
        "created_at": u.get("created_at"),
    }


def share_url(slug: str | None) -> str | None:
    if not slug:
        return None
    return f"{get_settings().public_web_url.rstrip('/')}/s/{slug}"


def ser_board(b: dict, stats: dict | None = None) -> dict:
    st = stats or {}
    return {
        "id": str(b["_id"]),
        "name": b["name"],
        "emoji": b.get("emoji"),
        "position": b.get("position", 0),
        "public": bool(b.get("public")),
        "gift_mode": bool(b.get("gift_mode")),
        "slug": b.get("slug"),
        "share_url": share_url(b.get("slug")) if b.get("public") else None,
        "item_count": st.get("item_count", 0),
        "bought_count": st.get("bought_count", 0),
        "totals": st.get("totals", {}),
        "previews": st.get("previews", []),
        "created_at": b.get("created_at"),
    }


def ser_item(d: dict) -> dict:
    """Owner view. Never exposes gift reservations (surprise stays a surprise)."""
    return {
        "id": str(d["_id"]),
        "board_id": str(d["board_id"]),
        "title": d["title"],
        "price": d.get("price"),
        "url": d.get("url"),
        "store": d.get("store"),
        "description": d.get("description"),
        "images": d.get("images", []),
        "priority": d.get("priority", "want"),
        "notes": d.get("notes"),
        "status": d.get("status", "wishlist"),
        "bought_at": d.get("bought_at"),
        "position": d.get("position", 0),
        "created_at": d.get("created_at"),
        "updated_at": d.get("updated_at"),
    }

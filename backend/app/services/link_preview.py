"""Fetch a product link and extract title / image / price / short description.

Order of sources: JSON-LD schema.org Product -> Open Graph / product meta -> <title> & meta description.
Amazon is intentionally disabled for now (returns supported=False so the app falls back to manual entry).
"""
import json
import re
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from ..currencies import CURRENCIES
from ..utils import short_description, store_of
from .ssrf import BlockedURL, assert_public_url

MAX_BYTES = 1_500_000
MAX_REDIRECTS = 5
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0 Mobile Safari/537.36",
    "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.5",
    "Accept-Language": "en-US,en;q=0.9",
}

_AMAZON_TLDS = r"(com|in|co\.uk|de|fr|it|es|ca|com\.au|ae|nl|se|pl|sg|sa|eg|com\.br|com\.mx|co\.jp|com\.tr|com\.be|cn)"
AMAZON_HOST = re.compile(rf"(^|\.)amazon\.{_AMAZON_TLDS}$|^(amzn\.(to|in|eu|asia|com)|a\.co)$")


class PreviewError(Exception):
    pass


def is_amazon(host: str | None) -> bool:
    return bool(host and AMAZON_HOST.search(host.lower()))


def normalize_url(raw: str) -> str:
    u = raw.strip()
    if not u:
        raise PreviewError("Paste a link first")
    if not re.match(r"^[a-z][a-z0-9+.-]*://", u, re.I):
        u = "https://" + u
    parts = urlparse(u)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise PreviewError("That doesn't look like a web link")
    return u


# ---------- price helpers ----------
def parse_price(raw) -> float | None:
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return float(raw) if raw >= 0 else None
    s = re.sub(r"[^\d.,]", "", str(raw)).strip(".,")
    if not s or not any(c.isdigit() for c in s):
        return None
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):  # 1.299,00
            s = s.replace(".", "").replace(",", ".")
        else:  # 1,299.00
            s = s.replace(",", "")
    elif "," in s:
        parts = s.split(",")
        if len(parts) > 2 or len(parts[-1]) == 3:  # 8,999 / 1,234,567
            s = s.replace(",", "")
        else:  # 12,50
            s = s.replace(",", ".")
    elif "." in s:
        parts = s.split(".")
        if len(parts) > 2:  # 1.234.567
            s = s.replace(".", "")
        elif len(parts[-1]) == 3 and parts[0] not in ("0", ""):  # 1.299 (European thousands)
            s = s.replace(".", "")
    try:
        v = float(s)
    except ValueError:
        return None
    return v if 0 <= v < 1e9 else None


_SYMBOLS = [("NZ$", "NZD"), ("A$", "AUD"), ("C$", "CAD"), ("S$", "SGD"), ("CN¥", "CNY"), ("RMB", "CNY"),
            ("₹", "INR"), ("Rs.", "INR"), ("Rs ", "INR"), ("€", "EUR"), ("£", "GBP"), ("₱", "PHP"),
            ("¥", "CNY"), ("￥", "CNY")]
_TLD_CURRENCY = [(".co.uk", "GBP"), (".uk", "GBP"), (".com.au", "AUD"), (".au", "AUD"), (".in", "INR"),
                 (".de", "EUR"), (".it", "EUR"), (".fr", "EUR"), (".es", "EUR"), (".nl", "EUR"), (".pt", "EUR"),
                 (".ie", "EUR"), (".ae", "AED"), (".cn", "CNY"), (".ca", "CAD"), (".nz", "NZD"), (".sg", "SGD")]


def currency_from_text(text: str | None) -> str | None:
    if not text:
        return None
    for sym, code in _SYMBOLS:
        if sym in text:
            return code
    for code in CURRENCIES:
        if re.search(rf"\b{code}\b", text):
            return code
    return None


def currency_from_host(host: str | None) -> str | None:
    h = (host or "").lower()
    for tld, code in _TLD_CURRENCY:
        if h.endswith(tld):
            return code
    return None


def _clean_code(code) -> str | None:
    c = str(code or "").strip().upper()
    return c if c in CURRENCIES else None


# ---------- JSON-LD ----------
def _walk(obj):
    if isinstance(obj, list):
        for o in obj:
            yield from _walk(o)
    elif isinstance(obj, dict):
        yield obj
        for key in ("@graph", "hasVariant", "mainEntity"):
            if key in obj:
                yield from _walk(obj[key])


def _is_type(node: dict, name: str) -> bool:
    t = node.get("@type")
    return t == name or (isinstance(t, list) and name in t)


def _first_image(v) -> str | None:
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        for x in v:
            r = _first_image(x)
            if r:
                return r
    if isinstance(v, dict):
        return v.get("url") or v.get("contentUrl")
    return None


def _offer(offers) -> tuple[float | None, str | None]:
    if isinstance(offers, list):
        for o in offers:
            p, c = _offer(o)
            if p is not None:
                return p, c
        return None, None
    if not isinstance(offers, dict):
        return None, None
    spec = offers.get("priceSpecification")
    if isinstance(spec, list):
        spec = spec[0] if spec else None
    price = offers.get("price")
    if price in (None, ""):
        price = offers.get("lowPrice")
    if price in (None, "") and isinstance(spec, dict):
        price = spec.get("price")
    cur = offers.get("priceCurrency") or (spec.get("priceCurrency") if isinstance(spec, dict) else None)
    if price in (None, "") and "offers" in offers:
        return _offer(offers["offers"])
    return parse_price(price), _clean_code(cur)


def _from_jsonld(soup: BeautifulSoup) -> dict:
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or tag.get_text() or "")
        except (ValueError, TypeError):
            continue
        for node in _walk(data):
            if _is_type(node, "Product") or _is_type(node, "ProductGroup"):
                price, cur = _offer(node.get("offers"))
                return {
                    "title": node.get("name"),
                    "image": _first_image(node.get("image")),
                    "description": node.get("description"),
                    "price": price,
                    "currency": cur,
                }
    return {}


def _meta(soup: BeautifulSoup, *names: str) -> str | None:
    for n in names:
        tag = soup.find("meta", attrs={"property": n}) or soup.find("meta", attrs={"name": n}) or soup.find(
            "meta", attrs={"itemprop": n}
        )
        if tag and tag.get("content"):
            return tag["content"].strip()
    return None


def parse_html(html: str, url: str) -> dict:
    """Pure function: returns {title, image, description, price: {amount, currency}|None, source}."""
    soup = BeautifulSoup(html, "html.parser")
    ld = _from_jsonld(soup)
    host = urlparse(url).hostname

    title = ld.get("title") or _meta(soup, "og:title", "twitter:title")
    if not title and soup.title and soup.title.string:
        title = soup.title.string
    image = ld.get("image") or _meta(soup, "og:image:secure_url", "og:image", "twitter:image")
    desc = ld.get("description") or _meta(soup, "og:description", "twitter:description", "description")

    price, cur = ld.get("price"), ld.get("currency")
    source = "json-ld" if ld else "meta"
    if price is None:
        raw = _meta(soup, "product:price:amount", "og:price:amount", "price")
        price = parse_price(raw)
        cur = cur or _clean_code(_meta(soup, "product:price:currency", "og:price:currency", "priceCurrency"))
    if price is not None and not cur:
        cur = currency_from_host(host)

    out_price = {"amount": round(price, 2), "currency": cur} if price is not None and cur else None
    # price found but currency unknown: still return the amount so the app can ask / use the user's currency
    if price is not None and not cur:
        out_price = {"amount": round(price, 2), "currency": None}

    return {
        "title": " ".join(title.split())[:200] if title else None,
        "image": urljoin(url, image) if image else None,
        "description": short_description(desc, 100) if desc else None,
        "price": out_price,
        "source": source if (title or image) else "none",
    }


# ---------- fetching ----------
async def _read_capped(resp: httpx.Response) -> bytes:
    buf = bytearray()
    async for chunk in resp.aiter_bytes():
        buf.extend(chunk)
        if len(buf) >= MAX_BYTES:
            break
    return bytes(buf)


def _decode(body: bytes, content_type: str) -> str:
    m = re.search(r"charset=([\w-]+)", content_type or "", re.I)
    enc = m.group(1) if m else "utf-8"
    try:
        return body.decode(enc, errors="replace")
    except LookupError:
        return body.decode("utf-8", errors="replace")


def _result(url: str, **kw) -> dict:
    base = {"url": url, "store": store_of(url), "supported": True, "reason": None, "title": None, "image": None,
            "description": None, "price": None, "source": "none"}
    base.update(kw)
    return base


async def fetch_preview(raw_url: str) -> dict:
    url = normalize_url(raw_url)
    hop = url
    async with httpx.AsyncClient(timeout=httpx.Timeout(8.0), headers=HEADERS, follow_redirects=False) as client:
        for _ in range(MAX_REDIRECTS + 1):
            if is_amazon(urlparse(hop).hostname):
                return _result(hop, supported=False, reason="amazon_disabled")
            try:
                await assert_public_url(hop)
            except BlockedURL as e:
                raise PreviewError(str(e))
            try:
                async with client.stream("GET", hop) as resp:
                    if resp.is_redirect and resp.headers.get("location"):
                        hop = urljoin(hop, resp.headers["location"])
                        continue
                    if resp.status_code >= 400:
                        raise PreviewError("That store didn't let us read the page. Add the details manually.")
                    ctype = resp.headers.get("content-type", "")
                    if "html" not in ctype and "xml" not in ctype:
                        raise PreviewError("That link isn't a web page")
                    html = _decode(await _read_capped(resp), ctype)
            except httpx.HTTPError:
                raise PreviewError("Couldn't reach that website")
            return _result(hop, **parse_html(html, hop))
    raise PreviewError("Too many redirects")

import pytest

from app.services import link_preview as lp
from app.services.ssrf import BlockedURL, assert_public_url
from app.utils import short_description


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("₹8,999.00", 8999.0),
        ("8,999", 8999.0),
        ("1,299.50", 1299.5),
        ("1.299,00", 1299.0),
        ("12,50", 12.5),
        ("1 299,00 €", 1299.0),
        ("1.234.567", 1234567.0),
        ("0.999", 0.999),
        ("8999.00", 8999.0),
        (449, 449.0),
        ("free", None),
        (None, None),
        ("", None),
    ],
)
def test_parse_price(raw, expected):
    assert lp.parse_price(raw) == expected


def test_currency_detection():
    assert lp.currency_from_text("₹8,999") == "INR"
    assert lp.currency_from_text("A$49.00") == "AUD"
    assert lp.currency_from_text("Price: 49 AED") == "AED"
    assert lp.currency_from_text("$49") is None
    assert lp.currency_from_host("shop.example.co.uk") == "GBP"
    assert lp.currency_from_host("example.de") == "EUR"
    assert lp.currency_from_host("example.com") is None


def test_amazon_hosts_are_detected():
    for h in ["amazon.in", "www.amazon.com", "amazon.co.uk", "smile.amazon.de", "amzn.to", "a.co", "amzn.in"]:
        assert lp.is_amazon(h), h
    for h in ["flipkart.com", "notamazon.in", "amazon.evil.com.example.org", "myntra.com"]:
        assert not lp.is_amazon(h), h


def test_short_description_limits():
    long = "Over-ear wireless headphones with adaptive noise cancelling, forty hours of battery and fast USB-C charging for travel."
    out = short_description(long, 100)
    assert len(out) <= 100 and out.endswith("…")
    assert short_description("  tiny   text ") == "tiny text"


JSONLD = """<html><head><title>x</title>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"Product","name":"Mushroom Table Lamp",
"image":["/img/lamp.jpg"],"description":"A cosy mushroom lamp for your desk or bedside. It gives a warm glow and has a touch dimmer for late nights.",
"offers":{"@type":"Offer","price":"1,899.00","priceCurrency":"inr"}}</script></head><body></body></html>"""

OG = """<html><head><meta property="og:title" content="Retro Court Sneakers">
<meta property="og:image" content="https://cdn.example.com/s.jpg"><meta property="og:description" content="Low-top sneakers">
<meta property="product:price:amount" content="49,99"><meta property="product:price:currency" content="EUR"></head></html>"""

GRAPH = """<script type="application/ld+json">{"@graph":[{"@type":"WebSite"},{"@type":["Product","Thing"],"name":"Desk Mat",
"image":{"url":"https://x.com/m.png"},"offers":[{"@type":"Offer","priceSpecification":{"price":"24.90","priceCurrency":"GBP"}}]}]}</script>"""


def test_parse_jsonld_product():
    r = lp.parse_html(JSONLD, "https://shop.example.in/lamp")
    assert r["title"] == "Mushroom Table Lamp"
    assert r["image"] == "https://shop.example.in/img/lamp.jpg"
    assert r["price"] == {"amount": 1899.0, "currency": "INR"}
    assert len(r["description"]) <= 100
    assert r["source"] == "json-ld"


def test_parse_open_graph_with_european_price():
    r = lp.parse_html(OG, "https://shop.example.de/p/1")
    assert r["title"] == "Retro Court Sneakers"
    assert r["price"] == {"amount": 49.99, "currency": "EUR"}
    assert r["image"] == "https://cdn.example.com/s.jpg"


def test_parse_graph_and_offer_list():
    r = lp.parse_html(GRAPH, "https://shop.example.co.uk/x")
    assert r["title"] == "Desk Mat"
    assert r["price"] == {"amount": 24.9, "currency": "GBP"}
    assert r["image"] == "https://x.com/m.png"


def test_parse_price_without_currency_uses_tld_then_none():
    html = '<meta property="og:title" content="T"><meta property="product:price:amount" content="10">'
    assert lp.parse_html(html, "https://shop.example.in/x")["price"]["currency"] == "INR"
    assert lp.parse_html(html, "https://shop.example.com/x")["price"] == {"amount": 10.0, "currency": None}


def test_parse_junk_html_is_safe():
    r = lp.parse_html("<html><body>nothing here</body></html>", "https://a.com")
    assert r["title"] is None and r["price"] is None and r["source"] == "none"


@pytest.mark.parametrize(
    "url",
    ["http://127.0.0.1/x", "http://localhost/x", "http://10.0.0.5/", "http://169.254.169.254/latest/meta-data",
     "http://[::1]/", "http://192.168.1.1/", "ftp://example.com/", "http://example.com:8080/", "http://[::ffff:127.0.0.1]/"],
)
async def test_ssrf_blocks_internal_targets(url):
    with pytest.raises(BlockedURL):
        await assert_public_url(url)


async def test_ssrf_allows_public_ip():
    await assert_public_url("https://8.8.8.8/")


async def test_amazon_links_return_unsupported_without_fetching():
    r = await lp.fetch_preview("https://www.amazon.in/dp/B0CX1R7QZK")
    assert r["supported"] is False and r["reason"] == "amazon_disabled" and r["store"] == "amazon.in"
    r2 = await lp.fetch_preview("amzn.to/3abc")
    assert r2["reason"] == "amazon_disabled"


async def test_bad_input():
    with pytest.raises(lp.PreviewError):
        await lp.fetch_preview("   ")
    with pytest.raises(lp.PreviewError):
        await lp.fetch_preview("http://127.0.0.1:8000/admin")

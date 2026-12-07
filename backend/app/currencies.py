"""Currencies and countries the app supports.

Keep in sync with mobile/src/currency/data.ts and web/src/lib/currency.ts.
"""

CURRENCIES: dict[str, dict[str, str]] = {
    "INR": {"symbol": "₹", "name": "Indian Rupee", "locale": "en-IN"},
    "USD": {"symbol": "$", "name": "US Dollar", "locale": "en-US"},
    "GBP": {"symbol": "£", "name": "British Pound", "locale": "en-GB"},
    "EUR": {"symbol": "€", "name": "Euro", "locale": "en-IE"},
    "AUD": {"symbol": "A$", "name": "Australian Dollar", "locale": "en-AU"},
    "CAD": {"symbol": "C$", "name": "Canadian Dollar", "locale": "en-CA"},
    "NZD": {"symbol": "NZ$", "name": "New Zealand Dollar", "locale": "en-NZ"},
    "SGD": {"symbol": "S$", "name": "Singapore Dollar", "locale": "en-SG"},
    "ZAR": {"symbol": "R", "name": "South African Rand", "locale": "en-ZA"},
    "PHP": {"symbol": "₱", "name": "Philippine Peso", "locale": "en-PH"},
    "AED": {"symbol": "AED", "name": "UAE Dirham", "locale": "en-AE"},
    "CNY": {"symbol": "¥", "name": "Chinese Yuan", "locale": "zh-CN"},
}

# country code -> (name, currency)
COUNTRIES: dict[str, tuple[str, str]] = {
    "IN": ("India", "INR"),
    "US": ("United States", "USD"),
    "GB": ("United Kingdom", "GBP"),
    "AU": ("Australia", "AUD"),
    "CA": ("Canada", "CAD"),
    "NZ": ("New Zealand", "NZD"),
    "IE": ("Ireland", "EUR"),
    "SG": ("Singapore", "SGD"),
    "ZA": ("South Africa", "ZAR"),
    "PH": ("Philippines", "PHP"),
    "DE": ("Germany", "EUR"),
    "IT": ("Italy", "EUR"),
    "FR": ("France", "EUR"),
    "ES": ("Spain", "EUR"),
    "NL": ("Netherlands", "EUR"),
    "PT": ("Portugal", "EUR"),
    "AE": ("United Arab Emirates", "AED"),
    "CN": ("China", "CNY"),
}

DEFAULT_CURRENCY = "USD"

# Rough values (per 1 USD) used only if the live rates API is down AND nothing is cached yet.
FALLBACK_RATES: dict[str, float] = {
    "USD": 1.0,
    "INR": 88.0,
    "GBP": 0.76,
    "EUR": 0.86,
    "AUD": 1.53,
    "CAD": 1.40,
    "NZD": 1.75,
    "SGD": 1.30,
    "ZAR": 17.5,
    "PHP": 58.0,
    "AED": 3.6725,
    "CNY": 7.1,
}


def currency_for_country(country: str | None) -> str:
    if not country:
        return DEFAULT_CURRENCY
    return COUNTRIES.get(country.upper(), ("", DEFAULT_CURRENCY))[1]

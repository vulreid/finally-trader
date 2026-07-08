import csv
import math
from datetime import UTC, datetime
from io import StringIO

import httpx

from .config import get_settings

STOOQ_SYMBOLS = {
    "BRK.B": "brk-b.us",
}

BASE_PRICES = {
    "AAPL": 214.2,
    "MSFT": 497.8,
    "NVDA": 159.4,
    "AMZN": 224.9,
    "GOOGL": 178.6,
    "META": 712.1,
    "BRK.B": 421.5,
    "LLY": 786.2,
    "JPM": 289.7,
    "AVGO": 274.3,
}

POLYGON_SYMBOLS = {
    "BRK.B": "BRK.B",
}


def stooq_symbol(symbol: str) -> str:
    return STOOQ_SYMBOLS.get(symbol.upper(), f"{symbol.lower()}.us")


def polygon_symbol(symbol: str) -> str:
    return POLYGON_SYMBOLS.get(symbol.upper(), symbol.upper())


def simulated_quote(symbol: str, name: str) -> dict:
    base = BASE_PRICES.get(symbol, 100.0)
    seed = sum(ord(char) for char in symbol)
    tick_bucket = int(datetime.now(UTC).timestamp() // 3)
    wave = math.sin((tick_bucket + seed) / 17) * 0.018
    drift = ((seed % 11) - 5) * 0.001
    price = round(base * (1 + wave + drift), 2)
    previous = round(base * (1 - drift), 2)
    return {
        "symbol": symbol,
        "name": name,
        "price": price,
        "previous_close": previous,
        "source": "simulated",
        "updated_at": datetime.now(UTC).isoformat(),
        "history": simulated_history(symbol, price),
    }


def simulated_history(symbol: str, current: float) -> list[float]:
    seed = sum(ord(char) for char in symbol)
    values = []
    for index in range(24):
        wave = math.sin((index + seed) / 3.2) * 0.018
        values.append(round(current * (1 + wave - (23 - index) * 0.0008), 2))
    values[-1] = current
    return values


async def stooq_quote(symbol: str, name: str) -> dict | None:
    url = f"https://stooq.com/q/l/?s={stooq_symbol(symbol)}&f=sd2t2ohlcv&h&e=csv"
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            response = await client.get(url)
            response.raise_for_status()
    except Exception:
        return None

    rows = list(csv.DictReader(StringIO(response.text)))
    if not rows:
        return None
    row = rows[0]
    close = row.get("Close")
    if not close or close == "N/D":
        return None
    price = float(close)
    open_price = row.get("Open")
    previous = float(open_price) if open_price and open_price != "N/D" else price
    return {
        "symbol": symbol,
        "name": name,
        "price": round(price, 2),
        "previous_close": round(previous, 2),
        "source": "stooq",
        "updated_at": datetime.now(UTC).isoformat(),
        "history": simulated_history(symbol, round(price, 2)),
    }


async def polygon_quote(symbol: str, name: str, provider: str) -> dict | None:
    settings = get_settings()
    if provider == "massive":
        api_key = settings.massive_api_key or settings.polygon_api_key
    else:
        api_key = settings.polygon_api_key or settings.massive_api_key
    if not api_key:
        return None
    source = "massive" if api_key == settings.massive_api_key else "polygon"
    ticker = polygon_symbol(symbol)
    url = f"https://api.polygon.io/v2/aggs/ticker/{ticker}/prev"
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            response = await client.get(
                url,
                params={"adjusted": "true", "apiKey": api_key},
            )
            response.raise_for_status()
    except Exception:
        return None
    payload = response.json()
    rows = payload.get("results") or []
    if not rows:
        return None
    row = rows[0]
    price = float(row.get("c") or row.get("vw") or 0)
    previous = float(row.get("o") or price)
    if price <= 0:
        return None
    return {
        "symbol": symbol,
        "name": name,
        "price": round(price, 2),
        "previous_close": round(previous, 2),
        "source": source,
        "updated_at": datetime.now(UTC).isoformat(),
        "history": simulated_history(symbol, round(price, 2)),
    }


async def quote_for(symbol: str, name: str, provider: str) -> dict:
    provider = provider.lower()
    if provider in {"auto", "polygon", "massive"}:
        quote = await polygon_quote(symbol, name, provider)
        if quote:
            return quote
    if provider in {"auto", "stooq"}:
        quote = await stooq_quote(symbol, name)
        if quote:
            return quote
    return simulated_quote(symbol, name)

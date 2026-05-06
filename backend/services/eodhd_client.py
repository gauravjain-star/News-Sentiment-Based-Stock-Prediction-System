import hashlib
from datetime import datetime, timedelta

import requests

from config import FINNHUB_API_KEY, FINNHUB_BASE_URL


def _get(endpoint: str, params: dict | None = None):
    p = {"token": FINNHUB_API_KEY, **(params or {})}
    r = requests.get(f"{FINNHUB_BASE_URL}/{endpoint}", params=p, timeout=15)
    r.raise_for_status()
    return r.json()


def _safe_float(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def fetch_news(ticker: str, days_back: int = 7):
    date_from = (datetime.utcnow() - timedelta(days=days_back)).strftime("%Y-%m-%d")
    date_to = datetime.utcnow().strftime("%Y-%m-%d")
    data = _get("company-news", {"symbol": ticker, "from": date_from, "to": date_to})
    articles = []
    for item in data if isinstance(data, list) else []:
        url = item.get("url", "")
        try:
            published_at = datetime.utcfromtimestamp(int(item.get("datetime", 0)))
        except Exception:
            published_at = datetime.utcnow()
        title = item.get("headline", "")
        content = item.get("summary") or title
        articles.append(
            {
                "id": hashlib.sha256(url.encode()).hexdigest(),
                "ticker": ticker,
                "title": title,
                "url": url,
                "published_at": published_at,
                "content": content,
            }
        )
    return articles


def fetch_ltp(ticker: str) -> float:
    data = _get("quote", {"symbol": ticker})
    return _safe_float(data.get("c") or data.get("pc") or 0.0)


def fetch_eod_prices(ticker: str, days_back: int = 30):
    end_dt = datetime.utcnow()
    start_dt = end_dt - timedelta(days=days_back)
    data = _get(
        "stock/candle",
        {
            "symbol": ticker,
            "resolution": "D",
            "from": int(start_dt.timestamp()),
            "to": int(end_dt.timestamp()),
        },
    )
    if not isinstance(data, dict) or data.get("s") != "ok":
        return []

    prices = []
    ts = data.get("t") or []
    opens = data.get("o") or []
    highs = data.get("h") or []
    lows = data.get("l") or []
    closes = data.get("c") or []
    volumes = data.get("v") or []
    size = min(len(ts), len(opens), len(highs), len(lows), len(closes), len(volumes))

    for i in range(size):
        prices.append(
            {
                "date": datetime.utcfromtimestamp(int(ts[i])).strftime("%Y-%m-%d"),
                "open": _safe_float(opens[i]),
                "high": _safe_float(highs[i]),
                "low": _safe_float(lows[i]),
                "close": _safe_float(closes[i]),
                "volume": _safe_float(volumes[i]),
            }
        )
    return prices

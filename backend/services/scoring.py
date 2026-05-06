import math
from datetime import datetime

SOURCE_TIER = {"reuters.com": 1.0, "bloomberg.com": 1.0, "wsj.com": 0.95, "ft.com": 0.95, "cnbc.com": 0.85, "marketwatch.com": 0.80, "seekingalpha.com": 0.70, "benzinga.com": 0.65, "moneycontrol.com": 0.75, "economictimes.indiatimes.com": 0.75, "livemint.com": 0.70}
DEFAULT_SOURCE_TIER = 0.5
RECENCY_LAMBDA = math.log(2) / 48


def relevance_score(title: str, ticker: str, url: str) -> float:
    root = ticker.split(".")[0].lower()
    txt = title.lower()
    mention_density = min(txt.count(root) / 2.0, 1.0) if root in txt else 0.3
    domain = url.split("/")[2].replace("www.", "") if url.startswith("http") else ""
    source = SOURCE_TIER.get(domain, DEFAULT_SOURCE_TIER)
    return round(mention_density * 0.6 + source * 0.4, 4)


def recency_score(published_at: datetime) -> float:
    hours_old = max((datetime.utcnow().replace(tzinfo=None) - published_at.replace(tzinfo=None)).total_seconds() / 3600, 0)
    return round(math.exp(-RECENCY_LAMBDA * hours_old), 4)


def article_score(sentiment: float, relevance: float, recency: float) -> float:
    return round(sentiment * relevance * recency, 4)
import math
from datetime import datetime

SOURCE_TIER = {"reuters.com": 1.0, "bloomberg.com": 1.0, "wsj.com": 0.95, "ft.com": 0.95, "cnbc.com": 0.85, "marketwatch.com": 0.80, "seekingalpha.com": 0.70, "benzinga.com": 0.65, "moneycontrol.com": 0.75, "economictimes.indiatimes.com": 0.75, "livemint.com": 0.70}
DEFAULT_SOURCE_TIER = 0.5
RECENCY_LAMBDA = math.log(2) / 48


def relevance_score(title: str, ticker: str, url: str) -> float:
    ticker_root = ticker.split(".")[0].lower()
    text = title.lower()
    in_headline = ticker_root in text
    mention_density = min(text.count(ticker_root) / 2.0, 1.0) if in_headline else 0.3
    domain = url.split("/")[2].replace("www.", "") if url.startswith("http") else ""
    source = SOURCE_TIER.get(domain, DEFAULT_SOURCE_TIER)
    return round(mention_density * 0.6 + source * 0.4, 4)


def recency_score(published_at: datetime) -> float:
    hours_old = max((datetime.utcnow().replace(tzinfo=None) - published_at.replace(tzinfo=None)).total_seconds() / 3600, 0)
    return round(math.exp(-RECENCY_LAMBDA * hours_old), 4)


def article_score(sentiment: float, relevance: float, recency: float) -> float:
    return round(sentiment * relevance * recency, 4)

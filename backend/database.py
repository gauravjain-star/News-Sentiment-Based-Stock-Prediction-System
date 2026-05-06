from datetime import datetime
from typing import List, Optional

from beanie import Document, init_beanie
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import Field

from config import MONGODB_DB, MONGODB_URI


class OTPRecord(Document):
    email: str
    otp: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime
    verified: bool = False

    class Settings:
        name = "otp_records"
        indexes = ["email"]


class User(Document):
    email: str
    hashed_password: str
    full_name: str
    is_verified: bool = False
    watchlist: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = None

    class Settings:
        name = "users"
        indexes = ["email"]


class Article(Document):
    id: str
    ticker: str
    title: str
    url: str
    published_at: datetime
    sentiment_score: float
    relevance_score: float
    recency_score: float
    article_score: float
    fetched_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "articles"
        indexes = ["ticker", "published_at", [("ticker", 1), ("published_at", -1)]]


class WeeklySignal(Document):
    ticker: str
    week_start: datetime
    week_end: datetime
    signal_score: float
    signal_label: str
    confidence: str
    article_count: int
    trade: dict
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "weekly_signals"
        indexes = ["ticker", [("ticker", 1), ("week_end", -1)]]


class StockPrice(Document):
    ticker: str
    date: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int

    class Settings:
        name = "stock_prices"
        indexes = [[("ticker", 1), ("date", -1)]]


async def init_db():
    client = AsyncIOMotorClient(MONGODB_URI)
    await init_beanie(
        database=client[MONGODB_DB],
        document_models=[OTPRecord, User, Article, WeeklySignal, StockPrice],
    )
    return client

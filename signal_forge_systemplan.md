# Cursor Prompt — Stock News Sentiment Signal System (Full Build)

> Paste this entire prompt into Cursor's AI input. It contains the complete specification for the system — auth, pipeline, dashboard — everything.

---

## OVERVIEW

Build a full-stack **Stock News Sentiment Signal System** from scratch. The system:

1. Shows a **Login / Signup page** on first load
2. Signup uses **email OTP verification via SMTP** before creating the account
3. All user credentials are stored in **MongoDB**
4. On successful login, the user lands on the **Trader Dashboard**
5. The dashboard runs a **stock sentiment analysis pipeline** that:
   - Fetches financial news from the **EODHD API** (free tier)
   - Scores each article using **ProsusAI/FinBERT** (free, local HuggingFace model)
   - Computes a **weekly sentiment signal** per stock (–100 to +100)
   - Classifies it as **Bullish / Neutral / Bearish**
   - Generates a full **trade recommendation** (entry, target, stop-loss, position size) using LTP + ATR
6. The pipeline runs **nightly via APScheduler** and can also be **triggered manually**
7. Each user has their own **watchlist of tickers**

---

## TECH STACK

- **Backend**: Python, FastAPI, Motor (async MongoDB), Beanie (ODM), APScheduler, python-jose (JWT auth), passlib (bcrypt), aiosmtplib (SMTP OTP)
- **ML**: HuggingFace Transformers — `ProsusAI/finbert` (runs locally, free)
- **Data**: EODHD API (free tier) — news, LTP, EOD prices
- **Database**: MongoDB (via Docker or MongoDB Atlas free tier)
- **Frontend**: React + Vite, React Router v6, Axios, Recharts, Tailwind CSS
- **Dev**: Docker Compose (MongoDB + backend + frontend)

---

## COMPLETE FOLDER STRUCTURE

Create exactly this structure:

```
stock-signal-system/
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── scheduler.py
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── services/
│   │   ├── __init__.py
│   │   ├── eodhd_client.py
│   │   ├── sentiment_engine.py
│   │   ├── scoring.py
│   │   ├── aggregator.py
│   │   ├── signal_classifier.py
│   │   ├── trade_recommender.py
│   │   └── pipeline.py
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── stocks.py
│   │   ├── signals.py
│   │   └── pipeline_trigger.py
│   └── models/
│       ├── __init__.py
│       └── schemas.py
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── api.js
│       ├── context/
│       │   └── AuthContext.jsx
│       ├── pages/
│       │   ├── AuthPage.jsx       ← Login + Signup + OTP in one page
│       │   └── Dashboard.jsx
│       └── components/
│           ├── StockCard.jsx
│           ├── TradePanel.jsx
│           ├── SignalBadge.jsx
│           ├── NewsTimeline.jsx
│           ├── ScoreChart.jsx
│           ├── WatchlistManager.jsx
│           └── PipelineStatus.jsx
├── data/
│   └── default_tickers.json
├── .env
├── .gitignore
├── docker-compose.yml
└── Makefile
```

---

## FILE-BY-FILE SPECIFICATION

### `.env`
```
EODHD_API_KEY=demo
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB=stock_signal
JWT_SECRET=change_this_to_a_long_random_string_in_production
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=10080

# SMTP config (use Gmail App Password or any SMTP provider)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password
SMTP_FROM=your_email@gmail.com

BULLISH_THRESHOLD=30
BEARISH_THRESHOLD=-30
```

---

### `backend/requirements.txt`
```
fastapi==0.111.0
uvicorn==0.29.0
motor==3.4.0
beanie==1.26.0
pymongo==4.7.2
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
aiosmtplib==3.0.1
requests==2.31.0
python-dotenv==1.0.1
transformers==4.41.0
torch==2.3.0
apscheduler==3.10.4
pydantic[email]==2.7.1
scipy==1.13.0
pytest==8.2.0
httpx==0.27.0
```

---

### `backend/config.py`
```python
import os
from dotenv import load_dotenv

load_dotenv()

EODHD_API_KEY    = os.getenv("EODHD_API_KEY", "demo")
EODHD_BASE_URL   = "https://eodhd.com/api"

MONGODB_URI      = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB       = os.getenv("MONGODB_DB", "stock_signal")

JWT_SECRET           = os.getenv("JWT_SECRET", "dev_secret_change_me")
JWT_ALGORITHM        = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES   = int(os.getenv("JWT_EXPIRE_MINUTES", 10080))

SMTP_HOST        = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT        = int(os.getenv("SMTP_PORT", 587))
SMTP_USER        = os.getenv("SMTP_USER", "")
SMTP_PASSWORD    = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM        = os.getenv("SMTP_FROM", "")

BULLISH_THRESHOLD  = float(os.getenv("BULLISH_THRESHOLD", 30))
BEARISH_THRESHOLD  = float(os.getenv("BEARISH_THRESHOLD", -30))

ATR_PERIOD                 = 14
STOP_LOSS_ATR_MULTIPLIER   = 1.5
TARGET_ATR_MULTIPLIER      = 3.0
MAX_POSITION_PCT           = 0.05
KELLY_FRACTION             = 0.5
RECENCY_HALF_LIFE_HOURS    = 48

PIPELINE_HOUR_UTC    = 13
PIPELINE_MINUTE_UTC  = 30
OTP_EXPIRE_MINUTES   = 10
```

---

### `backend/database.py`

Define all Beanie document models and the `init_db()` function:

```python
from beanie import Document, init_beanie
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import Field, EmailStr
from datetime import datetime
from typing import Optional, List
from config import MONGODB_URI, MONGODB_DB


class OTPRecord(Document):
    """Temporary OTP stored during signup verification. TTL-deleted after use."""
    email: str
    otp: str                          # bcrypt-hashed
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
    watchlist: List[str] = Field(default_factory=list)   # e.g. ["AAPL.US", "TCS.NSE"]
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = None

    class Settings:
        name = "users"
        indexes = ["email"]          # unique enforced at app level


class Article(Document):
    id: str                           # SHA-256 of URL — natural dedup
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
        indexes = [
            "ticker",
            "published_at",
            [("ticker", 1), ("published_at", -1)],
        ]


class WeeklySignal(Document):
    ticker: str
    week_start: datetime
    week_end: datetime
    signal_score: float
    signal_label: str
    confidence: str
    article_count: int
    trade: dict                       # embedded trade recommendation
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "weekly_signals"
        indexes = [
            "ticker",
            [("ticker", 1), ("week_end", -1)],
        ]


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
```

---

### `backend/models/schemas.py`

```python
from pydantic import BaseModel, EmailStr
from typing import Optional, List


class SignupRequest(BaseModel):
    email: EmailStr
    full_name: str
    password: str          # min 8 chars — validate in router


class OTPVerifyRequest(BaseModel):
    email: EmailStr
    otp: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    full_name: str


class WatchlistUpdate(BaseModel):
    tickers: List[str]


class PipelineRunResponse(BaseModel):
    status: str
    message: str
```

---

### `backend/routers/auth.py`

Implement all auth endpoints:

```python
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
import random
import aiosmtplib
from email.message import EmailMessage

from database import User, OTPRecord
from models.schemas import SignupRequest, OTPVerifyRequest, LoginRequest, TokenResponse
from config import (JWT_SECRET, JWT_ALGORITHM, JWT_EXPIRE_MINUTES,
                    SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM,
                    OTP_EXPIRE_MINUTES)

router = APIRouter(tags=["auth"])
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


# ── Helpers ──────────────────────────────────────────────────────────────────

def hash_password(pw: str) -> str:
    return pwd_ctx.hash(pw)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_ctx.verify(plain, hashed)

def create_jwt(data: dict) -> str:
    payload = {**data, "exp": datetime.utcnow() + timedelta(minutes=JWT_EXPIRE_MINUTES)}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def send_otp_email(to_email: str, otp: str):
    msg = EmailMessage()
    msg["From"]    = SMTP_FROM
    msg["To"]      = to_email
    msg["Subject"] = "Your Stock Signal System OTP"
    msg.set_content(
        f"Your one-time password is: {otp}\n\nIt expires in {OTP_EXPIRE_MINUTES} minutes."
    )
    await aiosmtplib.send(
        msg,
        hostname=SMTP_HOST,
        port=SMTP_PORT,
        username=SMTP_USER,
        password=SMTP_PASSWORD,
        start_tls=True,
    )

async def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        email: str = payload.get("sub")
        if not email:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = await User.find_one(User.email == email)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


# ── Routes ───────────────────────────────────────────────────────────────────

@router.post("/signup")
async def signup(req: SignupRequest):
    """Step 1: Create unverified account + send OTP."""
    if len(req.password) < 8:
        raise HTTPException(400, "Password must be at least 8 characters")

    existing = await User.find_one(User.email == req.email)
    if existing and existing.is_verified:
        raise HTTPException(400, "Email already registered")

    # Create or overwrite unverified user
    if existing:
        await existing.delete()

    await User(
        email=req.email,
        full_name=req.full_name,
        hashed_password=hash_password(req.password),
        is_verified=False,
        watchlist=["AAPL.US", "TSLA.US", "AMZN.US"],  # defaults
    ).insert()

    # Generate 6-digit OTP
    otp = str(random.randint(100000, 999999))
    expires = datetime.utcnow() + timedelta(minutes=OTP_EXPIRE_MINUTES)

    # Delete any prior OTP for this email
    await OTPRecord.find(OTPRecord.email == req.email).delete()
    await OTPRecord(
        email=req.email,
        otp=hash_password(otp),   # store hashed
        expires_at=expires,
    ).insert()

    try:
        await send_otp_email(req.email, otp)
    except Exception as e:
        raise HTTPException(500, f"Failed to send OTP email: {str(e)}")

    return {"message": "OTP sent to your email. Verify to complete signup."}


@router.post("/verify-otp")
async def verify_otp(req: OTPVerifyRequest):
    """Step 2: Verify OTP and activate account."""
    record = await OTPRecord.find_one(OTPRecord.email == req.email)
    if not record:
        raise HTTPException(400, "No OTP found for this email. Please sign up again.")

    if datetime.utcnow() > record.expires_at:
        await record.delete()
        raise HTTPException(400, "OTP expired. Please sign up again.")

    if not verify_password(req.otp, record.otp):
        raise HTTPException(400, "Incorrect OTP.")

    # Activate user
    user = await User.find_one(User.email == req.email)
    if not user:
        raise HTTPException(400, "User not found. Please sign up again.")

    user.is_verified = True
    await user.save()
    await record.delete()

    # Issue JWT immediately after verification
    token = create_jwt({"sub": user.email})
    return TokenResponse(
        access_token=token,
        user_id=str(user.id),
        email=user.email,
        full_name=user.full_name,
    )


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest):
    user = await User.find_one(User.email == req.email)
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(401, "Invalid email or password")
    if not user.is_verified:
        raise HTTPException(403, "Account not verified. Check your email for OTP.")

    user.last_login = datetime.utcnow()
    await user.save()

    token = create_jwt({"sub": user.email})
    return TokenResponse(
        access_token=token,
        user_id=str(user.id),
        email=user.email,
        full_name=user.full_name,
    )


@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "full_name": current_user.full_name,
        "watchlist": current_user.watchlist,
        "created_at": current_user.created_at,
    }


@router.post("/resend-otp")
async def resend_otp(req: OTPVerifyRequest):
    """Resend OTP for the same email (user provides email only)."""
    user = await User.find_one(User.email == req.email)
    if not user:
        raise HTTPException(400, "Email not found. Please sign up first.")

    otp = str(random.randint(100000, 999999))
    expires = datetime.utcnow() + timedelta(minutes=OTP_EXPIRE_MINUTES)

    await OTPRecord.find(OTPRecord.email == req.email).delete()
    await OTPRecord(
        email=req.email,
        otp=hash_password(otp),
        expires_at=expires,
    ).insert()

    await send_otp_email(req.email, otp)
    return {"message": "OTP resent successfully."}
```

---

### `backend/routers/stocks.py`

```python
from fastapi import APIRouter, Depends
from database import WeeklySignal, StockPrice, User
from routers.auth import get_current_user
from models.schemas import WatchlistUpdate
from datetime import datetime, timedelta

router = APIRouter(tags=["stocks"])


@router.get("/watchlist")
async def get_watchlist(current_user: User = Depends(get_current_user)):
    return {"tickers": current_user.watchlist}


@router.put("/watchlist")
async def update_watchlist(
    body: WatchlistUpdate,
    current_user: User = Depends(get_current_user),
):
    current_user.watchlist = [t.upper() for t in body.tickers]
    await current_user.save()
    return {"tickers": current_user.watchlist}


@router.get("/{ticker}/signal")
async def get_stock_signal(
    ticker: str,
    current_user: User = Depends(get_current_user),
):
    signal = await WeeklySignal.find_one(
        WeeklySignal.ticker == ticker.upper(),
        sort=[("created_at", -1)],
    )
    if not signal:
        return {"error": "No signal found for this ticker yet. Run the pipeline first."}
    return signal


@router.get("/{ticker}/prices")
async def get_stock_prices(
    ticker: str,
    days: int = 30,
    current_user: User = Depends(get_current_user),
):
    since = datetime.utcnow() - timedelta(days=days)
    prices = await StockPrice.find(
        StockPrice.ticker == ticker.upper(),
        StockPrice.date >= since,
    ).sort(-StockPrice.date).to_list()
    return prices
```

---

### `backend/routers/signals.py`

```python
from fastapi import APIRouter, Depends, Query
from database import WeeklySignal, Article, User
from routers.auth import get_current_user
from datetime import datetime, timedelta

router = APIRouter(tags=["signals"])


@router.get("/weekly")
async def get_weekly_signals(current_user: User = Depends(get_current_user)):
    """Latest signal for every ticker in the user's watchlist."""
    results = []
    for ticker in current_user.watchlist:
        sig = await WeeklySignal.find_one(
            WeeklySignal.ticker == ticker,
            sort=[("created_at", -1)],
        )
        if sig:
            results.append(sig)
    return results


@router.get("/{ticker}/history")
async def get_signal_history(
    ticker: str,
    weeks: int = Query(8, ge=1, le=52),
    current_user: User = Depends(get_current_user),
):
    signals = await WeeklySignal.find(
        WeeklySignal.ticker == ticker.upper()
    ).sort(-WeeklySignal.created_at).limit(weeks).to_list()
    return signals


@router.get("/{ticker}/news")
async def get_ticker_news(
    ticker: str,
    days: int = Query(7, ge=1, le=30),
    current_user: User = Depends(get_current_user),
):
    since = datetime.utcnow() - timedelta(days=days)
    articles = await Article.find(
        Article.ticker == ticker.upper(),
        Article.published_at >= since,
    ).sort(-Article.published_at).to_list()
    return articles
```

---

### `backend/routers/pipeline_trigger.py`

```python
from fastapi import APIRouter, Depends, BackgroundTasks
from database import User, WeeklySignal
from routers.auth import get_current_user
from services.pipeline import run_pipeline_for_tickers

router = APIRouter(tags=["pipeline"])


@router.post("/run")
async def trigger_pipeline(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
):
    """Trigger pipeline for the logged-in user's watchlist."""
    tickers = current_user.watchlist
    background_tasks.add_task(run_pipeline_for_tickers, tickers)
    return {
        "status": "started",
        "message": f"Pipeline running for {len(tickers)} tickers in background.",
        "tickers": tickers,
    }


@router.get("/status")
async def pipeline_status(current_user: User = Depends(get_current_user)):
    latest = await WeeklySignal.find_one(sort=[("created_at", -1)])
    if not latest:
        return {"last_run": None, "message": "Pipeline has not run yet."}
    return {
        "last_run": latest.created_at,
        "last_ticker": latest.ticker,
    }
```

---

### `backend/services/eodhd_client.py`

```python
import requests
import hashlib
from datetime import datetime, timedelta
from config import EODHD_API_KEY, EODHD_BASE_URL


def _get(endpoint: str, params: dict = {}) -> dict | list:
    params = {"api_token": EODHD_API_KEY, "fmt": "json", **params}
    r = requests.get(f"{EODHD_BASE_URL}/{endpoint}", params=params, timeout=15)
    r.raise_for_status()
    return r.json()


def fetch_news(ticker: str, days_back: int = 7) -> list[dict]:
    date_from = (datetime.utcnow() - timedelta(days=days_back)).strftime("%Y-%m-%d")
    date_to   = datetime.utcnow().strftime("%Y-%m-%d")
    data = _get("news", {"s": ticker, "from": date_from, "to": date_to, "limit": 50})
    articles = []
    for item in (data if isinstance(data, list) else []):
        url = item.get("link", "")
        pub = item.get("date", "")
        try:
            published_at = datetime.fromisoformat(pub.replace("Z", "+00:00"))
        except Exception:
            published_at = datetime.utcnow()
        articles.append({
            "id":           hashlib.sha256(url.encode()).hexdigest(),
            "ticker":       ticker,
            "title":        item.get("title", ""),
            "url":          url,
            "published_at": published_at,
            "content":      item.get("content", item.get("title", "")),
        })
    return articles


def fetch_ltp(ticker: str) -> float:
    data = _get(f"real-time/{ticker}")
    return float(data.get("close") or data.get("previousClose") or 0)


def fetch_eod_prices(ticker: str, days_back: int = 30) -> list[dict]:
    date_from = (datetime.utcnow() - timedelta(days=days_back)).strftime("%Y-%m-%d")
    data = _get(f"eod/{ticker}", {"from": date_from, "order": "d"})
    return data if isinstance(data, list) else []
```

---

### `backend/services/sentiment_engine.py`

```python
from transformers import pipeline as hf_pipeline
import torch

_pipe = None


def _load_model():
    global _pipe
    if _pipe is None:
        _pipe = hf_pipeline(
            "sentiment-analysis",
            model="ProsusAI/finbert",
            tokenizer="ProsusAI/finbert",
            device=0 if torch.cuda.is_available() else -1,
            truncation=True,
            max_length=512,
        )
    return _pipe


def score_text(text: str) -> float:
    """
    Returns float from -1.0 (very negative) to +1.0 (very positive).
    Formula: P(positive) - P(negative)
    """
    pipe = _load_model()
    results = pipe(text[:512], top_k=3)
    scores = {r["label"].lower(): r["score"] for r in results}
    return round(scores.get("positive", 0.0) - scores.get("negative", 0.0), 4)
```

---

### `backend/services/scoring.py`

```python
import math
from datetime import datetime

SOURCE_TIER = {
    "reuters.com": 1.0, "bloomberg.com": 1.0, "wsj.com": 0.95,
    "ft.com": 0.95, "cnbc.com": 0.85, "marketwatch.com": 0.80,
    "seekingalpha.com": 0.70, "benzinga.com": 0.65,
    "moneycontrol.com": 0.75, "economictimes.indiatimes.com": 0.75,
    "livemint.com": 0.70,
}
DEFAULT_SOURCE_TIER = 0.5
RECENCY_LAMBDA = math.log(2) / 48   # half-life 48 hours


def relevance_score(title: str, ticker: str, url: str) -> float:
    ticker_root = ticker.split(".")[0].lower()
    text = title.lower()
    in_headline = ticker_root in text
    mention_density = min(text.count(ticker_root) / 2.0, 1.0) if in_headline else 0.3
    domain = url.split("/")[2].replace("www.", "") if url.startswith("http") else ""
    source = SOURCE_TIER.get(domain, DEFAULT_SOURCE_TIER)
    return round(mention_density * 0.6 + source * 0.4, 4)


def recency_score(published_at: datetime) -> float:
    hours_old = max((datetime.utcnow().replace(tzinfo=None) -
                     published_at.replace(tzinfo=None)).total_seconds() / 3600, 0)
    return round(math.exp(-RECENCY_LAMBDA * hours_old), 4)


def article_score(sentiment: float, relevance: float, recency: float) -> float:
    return round(sentiment * relevance * recency, 4)
```

---

### `backend/services/aggregator.py`

```python
import statistics


def aggregate_weekly(articles: list[dict]) -> dict:
    if not articles:
        return {"signal_score": 0.0, "article_count": 0}

    scores = [a["article_score"] for a in articles]

    # Outlier dampening at ±2 std dev
    if len(scores) >= 3:
        mean   = statistics.mean(scores)
        stdev  = statistics.stdev(scores)
        scores = [max(min(s, mean + 2*stdev), mean - 2*stdev) for s in scores]

    weights     = [a["relevance_score"] * a["recency_score"] for a in articles]
    total_w     = sum(weights) or 1.0
    weighted_avg = sum(s * w for s, w in zip(scores, weights)) / total_w

    signal_score = round(max(-100, min(100, weighted_avg * 100)), 2)

    return {
        "signal_score":   signal_score,
        "article_count":  len(articles),
    }
```

---

### `backend/services/signal_classifier.py`

```python
from config import BULLISH_THRESHOLD, BEARISH_THRESHOLD


def classify(signal_score: float, article_count: int) -> dict:
    if signal_score > BULLISH_THRESHOLD:
        label = "Bullish"
    elif signal_score < BEARISH_THRESHOLD:
        label = "Bearish"
    else:
        label = "Neutral"

    abs_score = abs(signal_score)
    if abs_score >= 60 and article_count >= 10:
        confidence = "High"
    elif abs_score >= 30 or article_count >= 5:
        confidence = "Medium"
    else:
        confidence = "Low"

    return {"label": label, "confidence": confidence}
```

---

### `backend/services/trade_recommender.py`

```python
from config import (STOP_LOSS_ATR_MULTIPLIER, TARGET_ATR_MULTIPLIER,
                    MAX_POSITION_PCT, KELLY_FRACTION, ATR_PERIOD)


def calculate_atr(prices: list[dict]) -> float:
    if len(prices) < 2:
        return 0.0
    trs = []
    for i in range(1, min(ATR_PERIOD + 1, len(prices))):
        h, l, pc = prices[i]["high"], prices[i]["low"], prices[i-1]["close"]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    return round(sum(trs) / len(trs), 4) if trs else 0.0


def build_recommendation(ltp: float, atr14: float, signal: dict) -> dict:
    label = signal["label"]
    score = signal["signal_score"]

    if label == "Neutral":
        return {"direction": "NO TRADE", "reason": "Signal in neutral zone (–30 to +30)"}

    buffer_pct = min(abs(score) / 100 * 0.015, 0.015)

    if label == "Bullish":
        entry     = round(ltp * (1 - buffer_pct), 2)
        stop_loss = round(entry - STOP_LOSS_ATR_MULTIPLIER * atr14, 2)
        target    = round(entry + TARGET_ATR_MULTIPLIER * atr14, 2)
        direction = "LONG"
    else:  # Bearish
        entry     = round(ltp * (1 + buffer_pct), 2)
        stop_loss = round(entry + STOP_LOSS_ATR_MULTIPLIER * atr14, 2)
        target    = round(entry - TARGET_ATR_MULTIPLIER * atr14, 2)
        direction = "SHORT"

    risk   = abs(entry - stop_loss)
    reward = abs(target - entry)
    rr     = round(reward / risk, 2) if risk else 0

    win_rate = {"High": 0.60, "Medium": 0.52, "Low": 0.48}.get(signal["confidence"], 0.50)
    odds     = rr if rr > 0 else 1
    kelly    = max((win_rate - (1 - win_rate) / odds) * KELLY_FRACTION, 0)
    pos_pct  = round(min(kelly, MAX_POSITION_PCT) * 100, 2)

    return {
        "direction":          direction,
        "entry_price":        entry,
        "target_price":       target,
        "stop_loss":          stop_loss,
        "risk_reward_ratio":  rr,
        "position_size_pct":  pos_pct,
        "atr14":              atr14,
        "ltp":                ltp,
    }
```

---

### `backend/services/pipeline.py`

```python
import logging
from datetime import datetime, timedelta
from database import Article, WeeklySignal, StockPrice
from services.eodhd_client import fetch_news, fetch_ltp, fetch_eod_prices
from services.sentiment_engine import score_text
from services.scoring import relevance_score, recency_score, article_score
from services.aggregator import aggregate_weekly
from services.signal_classifier import classify
from services.trade_recommender import calculate_atr, build_recommendation

log = logging.getLogger(__name__)


async def run_pipeline_for_tickers(tickers: list[str]):
    log.info(f"Pipeline started for {len(tickers)} tickers: {tickers}")

    for ticker in tickers:
        try:
            log.info(f"  → Processing {ticker}")

            # 1. Fetch news and score each article
            raw_articles = fetch_news(ticker, days_back=7)
            for art in raw_articles:
                if await Article.find_one(Article.id == art["id"]):
                    continue
                sent  = score_text(art["title"])
                rel   = relevance_score(art["title"], ticker, art["url"])
                rec   = recency_score(art["published_at"])
                score = article_score(sent, rel, rec)
                await Article(
                    id=art["id"], ticker=ticker, title=art["title"],
                    url=art["url"], published_at=art["published_at"],
                    sentiment_score=sent, relevance_score=rel,
                    recency_score=rec, article_score=score,
                ).insert()

            # 2. Aggregate last 7 days from DB
            since         = datetime.utcnow() - timedelta(days=7)
            week_articles = await Article.find(
                Article.ticker == ticker,
                Article.published_at >= since,
            ).to_list()

            agg = aggregate_weekly([
                {"article_score":   a.article_score,
                 "relevance_score": a.relevance_score,
                 "recency_score":   a.recency_score}
                for a in week_articles
            ])

            # 3. Classify
            clf = classify(agg["signal_score"], agg["article_count"])

            # 4. Price + ATR
            ltp    = fetch_ltp(ticker)
            prices = fetch_eod_prices(ticker, days_back=20)

            for p in prices:
                date = datetime.strptime(p["date"], "%Y-%m-%d")
                if not await StockPrice.find_one(StockPrice.ticker == ticker, StockPrice.date == date):
                    await StockPrice(
                        ticker=ticker, date=date,
                        open=p["open"], high=p["high"],
                        low=p["low"], close=p["close"], volume=p["volume"],
                    ).insert()

            atr   = calculate_atr(prices)
            trade = build_recommendation(ltp, atr, {**clf, "signal_score": agg["signal_score"]})

            # 5. Save signal
            await WeeklySignal(
                ticker=ticker,
                week_start=since,
                week_end=datetime.utcnow(),
                signal_score=agg["signal_score"],
                signal_label=clf["label"],
                confidence=clf["confidence"],
                article_count=agg["article_count"],
                trade=trade,
            ).insert()

            log.info(
                f"     ✓ {ticker} | {clf['label']} ({agg['signal_score']:.1f}) "
                f"| Entry {trade.get('entry_price')} | SL {trade.get('stop_loss')}"
            )

        except Exception as e:
            log.error(f"     ✗ Failed on {ticker}: {e}", exc_info=True)

    log.info("Pipeline complete.")
```

---

### `backend/main.py`

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from database import init_db
from scheduler import start_scheduler
from routers import auth, stocks, signals, pipeline_trigger
import logging

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    start_scheduler()
    yield


app = FastAPI(title="Stock Signal System", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router,             prefix="/auth")
app.include_router(stocks.router,           prefix="/stocks")
app.include_router(signals.router,          prefix="/signals")
app.include_router(pipeline_trigger.router, prefix="/pipeline")


@app.get("/health")
async def health():
    return {"status": "ok"}
```

---

### `backend/scheduler.py`

```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from config import PIPELINE_HOUR_UTC, PIPELINE_MINUTE_UTC
import logging

log = logging.getLogger(__name__)


def start_scheduler():
    from services.pipeline import run_pipeline_for_tickers
    from database import User

    async def nightly_job():
        """Run pipeline for all users' combined unique watchlists."""
        users = await User.find(User.is_verified == True).to_list()
        all_tickers = list({t for u in users for t in u.watchlist})
        log.info(f"Nightly pipeline: {len(all_tickers)} unique tickers")
        await run_pipeline_for_tickers(all_tickers)

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        nightly_job,
        trigger=CronTrigger(hour=PIPELINE_HOUR_UTC, minute=PIPELINE_MINUTE_UTC),
        id="nightly_pipeline",
        replace_existing=True,
    )
    scheduler.start()
    log.info(f"Scheduler running — pipeline at {PIPELINE_HOUR_UTC}:{PIPELINE_MINUTE_UTC:02d} UTC daily")
```

---

### `backend/Dockerfile`

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

---

### `docker-compose.yml`

```yaml
version: "3.9"

services:
  mongo:
    image: mongo:7.0
    container_name: stock_mongo
    ports:
      - "27017:27017"
    volumes:
      - mongo_data:/data/db
    environment:
      MONGO_INITDB_DATABASE: stock_signal

  backend:
    build: ./backend
    container_name: stock_backend
    ports:
      - "8000:8000"
    env_file: .env
    environment:
      MONGODB_URI: mongodb://mongo:27017
    depends_on:
      - mongo
    volumes:
      - ./data:/app/data
      - hf_model_cache:/root/.cache/huggingface

  frontend:
    build: ./frontend
    container_name: stock_frontend
    ports:
      - "5173:80"
    depends_on:
      - backend

volumes:
  mongo_data:
  hf_model_cache:
```

---

### `Makefile`

```makefile
install-backend:
	pip install -r backend/requirements.txt

install-frontend:
	cd frontend && npm install

run-backend:
	cd backend && uvicorn main:app --reload --port 8000

run-frontend:
	cd frontend && npm run dev

pipeline:
	cd backend && python -c "import asyncio; from services.pipeline import run_pipeline_for_tickers; asyncio.run(run_pipeline_for_tickers(['AAPL.US','TSLA.US']))"

docker-up:
	docker-compose up --build

docker-down:
	docker-compose down
```

---

### `data/default_tickers.json`

```json
["AAPL.US", "TSLA.US", "AMZN.US"]
```

---

## FRONTEND — Complete React App

### `frontend/package.json`

```json
{
  "name": "stock-signal-frontend",
  "version": "1.0.0",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "react-router-dom": "^6.23.0",
    "axios": "^1.7.2",
    "recharts": "^2.12.7"
  },
  "devDependencies": {
    "@vitejs/plugin-react": "^4.3.0",
    "vite": "^5.2.11",
    "tailwindcss": "^3.4.4",
    "autoprefixer": "^10.4.19",
    "postcss": "^8.4.38"
  }
}
```

### `frontend/vite.config.js`

```js
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/auth':     'http://localhost:8000',
      '/stocks':   'http://localhost:8000',
      '/signals':  'http://localhost:8000',
      '/pipeline': 'http://localhost:8000',
    }
  }
})
```

### `frontend/tailwind.config.js`

```js
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: { extend: {} },
  plugins: [],
}
```

### `frontend/postcss.config.js`

```js
export default {
  plugins: { tailwindcss: {}, autoprefixer: {} }
}
```

### `frontend/index.html`

```html
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Stock Signal System</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
```

### `frontend/src/main.jsx`

```jsx
import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
)
```

Create `frontend/src/index.css` with just:
```css
@tailwind base;
@tailwind components;
@tailwind utilities;
```

---

### `frontend/src/api.js`

```js
import axios from 'axios'

const api = axios.create({ baseURL: '/' })

api.interceptors.request.use(config => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  r => r,
  err => {
    if (err.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.href = '/'
    }
    return Promise.reject(err)
  }
)

export default api
```

---

### `frontend/src/context/AuthContext.jsx`

```jsx
import { createContext, useContext, useState, useEffect } from 'react'
import api from '../api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('token')
    if (token) {
      api.get('/auth/me')
        .then(r => setUser(r.data))
        .catch(() => localStorage.removeItem('token'))
        .finally(() => setLoading(false))
    } else {
      setLoading(false)
    }
  }, [])

  const login = (tokenData) => {
    localStorage.setItem('token', tokenData.access_token)
    setUser({
      id: tokenData.user_id,
      email: tokenData.email,
      full_name: tokenData.full_name,
    })
  }

  const logout = () => {
    localStorage.removeItem('token')
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, login, logout, loading }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
```

---

### `frontend/src/App.jsx`

```jsx
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import AuthPage from './pages/AuthPage'
import Dashboard from './pages/Dashboard'

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="flex items-center justify-center h-screen text-gray-500">Loading...</div>
  return user ? children : <Navigate to="/" replace />
}

function PublicRoute({ children }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="flex items-center justify-center h-screen text-gray-500">Loading...</div>
  return user ? <Navigate to="/dashboard" replace /> : children
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<PublicRoute><AuthPage /></PublicRoute>} />
          <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
```

---

### `frontend/src/pages/AuthPage.jsx`

Build a clean, professional auth page with three views: **Login**, **Signup**, and **OTP Verification**.

```jsx
import { useState } from 'react'
import { useAuth } from '../context/AuthContext'
import api from '../api'

const VIEWS = { LOGIN: 'login', SIGNUP: 'signup', OTP: 'otp' }

export default function AuthPage() {
  const { login } = useAuth()
  const [view, setView] = useState(VIEWS.LOGIN)
  const [form, setForm] = useState({ email: '', password: '', full_name: '', otp: '' })
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [loading, setLoading] = useState(false)
  const [pendingEmail, setPendingEmail] = useState('')

  const set = k => e => setForm(f => ({ ...f, [k]: e.target.value }))
  const clear = () => { setError(''); setSuccess('') }

  async function handleLogin(e) {
    e.preventDefault(); clear(); setLoading(true)
    try {
      const { data } = await api.post('/auth/login', { email: form.email, password: form.password })
      login(data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed')
    } finally { setLoading(false) }
  }

  async function handleSignup(e) {
    e.preventDefault(); clear(); setLoading(true)
    try {
      await api.post('/auth/signup', {
        email: form.email,
        password: form.password,
        full_name: form.full_name,
      })
      setPendingEmail(form.email)
      setSuccess('OTP sent! Check your email.')
      setView(VIEWS.OTP)
    } catch (err) {
      setError(err.response?.data?.detail || 'Signup failed')
    } finally { setLoading(false) }
  }

  async function handleVerifyOtp(e) {
    e.preventDefault(); clear(); setLoading(true)
    try {
      const { data } = await api.post('/auth/verify-otp', { email: pendingEmail, otp: form.otp })
      login(data)
    } catch (err) {
      setError(err.response?.data?.detail || 'OTP verification failed')
    } finally { setLoading(false) }
  }

  async function handleResendOtp() {
    clear(); setLoading(true)
    try {
      await api.post('/auth/resend-otp', { email: pendingEmail, otp: '' })
      setSuccess('New OTP sent to your email.')
    } catch (err) {
      setError('Failed to resend OTP.')
    } finally { setLoading(false) }
  }

  const inputClass = "w-full px-4 py-2.5 rounded-lg border border-gray-200 focus:outline-none focus:ring-2 focus:ring-indigo-400 text-sm bg-white"
  const btnClass = "w-full py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white font-medium text-sm transition disabled:opacity-60"

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 to-indigo-950 flex items-center justify-center p-4">
      <div className="w-full max-w-md">

        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-indigo-600 mb-4">
            <span className="text-2xl">📈</span>
          </div>
          <h1 className="text-2xl font-semibold text-white">Stock Signal System</h1>
          <p className="text-slate-400 text-sm mt-1">AI-powered news sentiment for smarter trading</p>
        </div>

        {/* Card */}
        <div className="bg-white rounded-2xl shadow-xl p-8">

          {/* Tab toggle (Login / Signup) — only show when not on OTP view */}
          {view !== VIEWS.OTP && (
            <div className="flex rounded-lg bg-gray-100 p-1 mb-6">
              {[VIEWS.LOGIN, VIEWS.SIGNUP].map(v => (
                <button key={v} onClick={() => { setView(v); clear() }}
                  className={`flex-1 py-2 rounded-md text-sm font-medium transition
                    ${view === v ? 'bg-white shadow text-indigo-600' : 'text-gray-500 hover:text-gray-700'}`}>
                  {v === VIEWS.LOGIN ? 'Login' : 'Sign Up'}
                </button>
              ))}
            </div>
          )}

          {/* OTP view header */}
          {view === VIEWS.OTP && (
            <div className="text-center mb-6">
              <div className="text-4xl mb-2">✉️</div>
              <h2 className="text-lg font-semibold text-gray-800">Verify your email</h2>
              <p className="text-sm text-gray-500 mt-1">Enter the 6-digit code sent to <strong>{pendingEmail}</strong></p>
            </div>
          )}

          {/* Error / Success banners */}
          {error && <div className="mb-4 px-4 py-2.5 rounded-lg bg-red-50 border border-red-200 text-red-600 text-sm">{error}</div>}
          {success && <div className="mb-4 px-4 py-2.5 rounded-lg bg-green-50 border border-green-200 text-green-600 text-sm">{success}</div>}

          {/* LOGIN FORM */}
          {view === VIEWS.LOGIN && (
            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Email</label>
                <input type="email" required value={form.email} onChange={set('email')} placeholder="you@example.com" className={inputClass} />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Password</label>
                <input type="password" required value={form.password} onChange={set('password')} placeholder="••••••••" className={inputClass} />
              </div>
              <button type="submit" disabled={loading} className={btnClass}>
                {loading ? 'Logging in...' : 'Login'}
              </button>
            </form>
          )}

          {/* SIGNUP FORM */}
          {view === VIEWS.SIGNUP && (
            <form onSubmit={handleSignup} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Full Name</label>
                <input type="text" required value={form.full_name} onChange={set('full_name')} placeholder="John Doe" className={inputClass} />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Email</label>
                <input type="email" required value={form.email} onChange={set('email')} placeholder="you@example.com" className={inputClass} />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Password <span className="text-gray-400">(min 8 characters)</span></label>
                <input type="password" required minLength={8} value={form.password} onChange={set('password')} placeholder="••••••••" className={inputClass} />
              </div>
              <button type="submit" disabled={loading} className={btnClass}>
                {loading ? 'Sending OTP...' : 'Create Account'}
              </button>
            </form>
          )}

          {/* OTP FORM */}
          {view === VIEWS.OTP && (
            <form onSubmit={handleVerifyOtp} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">6-Digit OTP</label>
                <input
                  type="text" required maxLength={6} minLength={6}
                  value={form.otp} onChange={set('otp')}
                  placeholder="123456"
                  className={`${inputClass} text-center text-xl tracking-widest font-mono`}
                />
              </div>
              <button type="submit" disabled={loading} className={btnClass}>
                {loading ? 'Verifying...' : 'Verify & Continue'}
              </button>
              <button type="button" onClick={handleResendOtp} disabled={loading}
                className="w-full py-2 text-sm text-indigo-600 hover:underline">
                Resend OTP
              </button>
              <button type="button" onClick={() => { setView(VIEWS.SIGNUP); clear() }}
                className="w-full py-2 text-sm text-gray-400 hover:text-gray-600">
                ← Back to Signup
              </button>
            </form>
          )}
        </div>

        <p className="text-center text-slate-500 text-xs mt-6">
          For informational purposes only. Not financial advice.
        </p>
      </div>
    </div>
  )
}
```

---

### `frontend/src/pages/Dashboard.jsx`

```jsx
import { useState, useEffect, useCallback } from 'react'
import { useAuth } from '../context/AuthContext'
import api from '../api'
import StockCard from '../components/StockCard'
import WatchlistManager from '../components/WatchlistManager'
import PipelineStatus from '../components/PipelineStatus'

export default function Dashboard() {
  const { user, logout } = useAuth()
  const [signals, setSignals] = useState([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('All')    // All | Bullish | Bearish | Neutral
  const [selectedTicker, setSelectedTicker] = useState(null)
  const [showWatchlist, setShowWatchlist] = useState(false)

  const fetchSignals = useCallback(async () => {
    setLoading(true)
    try {
      const { data } = await api.get('/signals/weekly')
      setSignals(data)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { fetchSignals() }, [fetchSignals])

  const filtered = signals.filter(s => filter === 'All' || s.signal_label === filter)

  return (
    <div className="min-h-screen bg-slate-50">

      {/* Navbar */}
      <nav className="bg-white border-b border-gray-200 px-6 py-3 flex items-center justify-between sticky top-0 z-10">
        <div className="flex items-center gap-2">
          <span className="text-xl">📈</span>
          <span className="font-semibold text-gray-800">Stock Signal</span>
        </div>
        <div className="flex items-center gap-3">
          <PipelineStatus onRunComplete={fetchSignals} />
          <button onClick={() => setShowWatchlist(true)}
            className="px-3 py-1.5 text-sm border border-gray-200 rounded-lg hover:bg-gray-50">
            Watchlist
          </button>
          <div className="flex items-center gap-2 pl-3 border-l border-gray-200">
            <span className="text-sm text-gray-600">Hi, {user?.full_name?.split(' ')[0]}</span>
            <button onClick={logout} className="text-sm text-red-500 hover:text-red-600">Logout</button>
          </div>
        </div>
      </nav>

      <div className="max-w-6xl mx-auto px-6 py-8">

        {/* Filter tabs */}
        <div className="flex items-center gap-2 mb-6">
          {['All', 'Bullish', 'Bearish', 'Neutral'].map(f => (
            <button key={f} onClick={() => setFilter(f)}
              className={`px-4 py-1.5 rounded-full text-sm font-medium transition
                ${filter === f
                  ? f === 'Bullish' ? 'bg-green-100 text-green-700'
                  : f === 'Bearish' ? 'bg-red-100 text-red-700'
                  : f === 'Neutral' ? 'bg-gray-200 text-gray-700'
                  : 'bg-indigo-100 text-indigo-700'
                  : 'bg-white border border-gray-200 text-gray-600 hover:bg-gray-50'}`}>
              {f}
              {f !== 'All' && (
                <span className="ml-1 text-xs opacity-70">
                  ({signals.filter(s => s.signal_label === f).length})
                </span>
              )}
            </button>
          ))}
          <span className="ml-auto text-sm text-gray-400">{filtered.length} stocks</span>
        </div>

        {/* Content */}
        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="h-48 bg-white rounded-xl border border-gray-200 animate-pulse" />
            ))}
          </div>
        ) : filtered.length === 0 ? (
          <div className="text-center py-20">
            <div className="text-5xl mb-4">🔍</div>
            <h3 className="text-lg font-medium text-gray-700">No signals yet</h3>
            <p className="text-gray-500 text-sm mt-1">Run the pipeline to generate signals for your watchlist.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {filtered.map(signal => (
              <StockCard
                key={signal._id}
                signal={signal}
                onClick={() => setSelectedTicker(selectedTicker === signal.ticker ? null : signal.ticker)}
                expanded={selectedTicker === signal.ticker}
              />
            ))}
          </div>
        )}
      </div>

      {/* Watchlist modal */}
      {showWatchlist && (
        <WatchlistManager onClose={() => { setShowWatchlist(false); fetchSignals() }} />
      )}
    </div>
  )
}
```

---

### `frontend/src/components/StockCard.jsx`

```jsx
import SignalBadge from './SignalBadge'
import TradePanel from './TradePanel'
import NewsTimeline from './NewsTimeline'
import ScoreChart from './ScoreChart'

export default function StockCard({ signal, onClick, expanded }) {
  const s = signal

  return (
    <div
      className={`bg-white rounded-xl border cursor-pointer transition-all
        ${expanded ? 'border-indigo-300 shadow-md col-span-1 md:col-span-2 lg:col-span-3' : 'border-gray-200 hover:border-gray-300 hover:shadow-sm'}`}
      onClick={onClick}
    >
      {/* Card header */}
      <div className="p-5">
        <div className="flex items-start justify-between mb-3">
          <div>
            <h3 className="font-semibold text-gray-900 text-lg">{s.ticker}</h3>
            <p className="text-sm text-gray-500">{s.article_count} articles · week ending {new Date(s.week_end).toLocaleDateString()}</p>
          </div>
          <SignalBadge label={s.signal_label} confidence={s.confidence} />
        </div>

        {/* Signal score bar */}
        <div className="mt-3">
          <div className="flex justify-between text-xs text-gray-400 mb-1">
            <span>Bearish –100</span>
            <span className="font-medium text-gray-700">Score: {s.signal_score > 0 ? '+' : ''}{s.signal_score?.toFixed(1)}</span>
            <span>Bullish +100</span>
          </div>
          <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all
                ${s.signal_label === 'Bullish' ? 'bg-green-400' : s.signal_label === 'Bearish' ? 'bg-red-400' : 'bg-gray-400'}`}
              style={{ width: `${((s.signal_score + 100) / 200) * 100}%` }}
            />
          </div>
        </div>
      </div>

      {/* Expanded detail */}
      {expanded && (
        <div className="border-t border-gray-100 p-5 grid grid-cols-1 lg:grid-cols-3 gap-6" onClick={e => e.stopPropagation()}>
          <div className="lg:col-span-1">
            <TradePanel trade={s.trade} />
          </div>
          <div className="lg:col-span-1">
            <ScoreChart ticker={s.ticker} />
          </div>
          <div className="lg:col-span-1">
            <NewsTimeline ticker={s.ticker} />
          </div>
        </div>
      )}
    </div>
  )
}
```

---

### `frontend/src/components/SignalBadge.jsx`

```jsx
export default function SignalBadge({ label, confidence }) {
  const colors = {
    Bullish: 'bg-green-100 text-green-700 border-green-200',
    Bearish: 'bg-red-100 text-red-700 border-red-200',
    Neutral: 'bg-gray-100 text-gray-600 border-gray-200',
  }
  const icons = { Bullish: '▲', Bearish: '▼', Neutral: '—' }

  return (
    <div className="flex flex-col items-end gap-1">
      <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-sm font-medium border ${colors[label] || colors.Neutral}`}>
        <span className="text-xs">{icons[label]}</span>
        {label}
      </span>
      <span className="text-xs text-gray-400">{confidence} confidence</span>
    </div>
  )
}
```

---

### `frontend/src/components/TradePanel.jsx`

```jsx
export default function TradePanel({ trade }) {
  if (!trade || trade.direction === 'NO TRADE') {
    return (
      <div className="bg-gray-50 rounded-xl p-4 text-center">
        <p className="text-gray-500 text-sm">No trade recommended</p>
        <p className="text-gray-400 text-xs mt-1">{trade?.reason}</p>
      </div>
    )
  }

  const isLong = trade.direction === 'LONG'
  const rows = [
    { label: 'Direction',   value: trade.direction,   highlight: true },
    { label: 'LTP',         value: `₹${trade.ltp?.toFixed(2)}` },
    { label: 'Entry',       value: `₹${trade.entry_price?.toFixed(2)}` },
    { label: 'Target',      value: `₹${trade.target_price?.toFixed(2)}`,  color: 'text-green-600' },
    { label: 'Stop Loss',   value: `₹${trade.stop_loss?.toFixed(2)}`,     color: 'text-red-500' },
    { label: 'Risk:Reward', value: `1 : ${trade.risk_reward_ratio}` },
    { label: 'Position',    value: `${trade.position_size_pct}% of capital` },
    { label: 'ATR (14)',    value: trade.atr14?.toFixed(2) },
  ]

  return (
    <div>
      <h4 className="text-sm font-medium text-gray-700 mb-3">Trade Plan</h4>
      <div className="bg-gray-50 rounded-xl overflow-hidden">
        {rows.map((row, i) => (
          <div key={i} className={`flex justify-between items-center px-4 py-2.5 text-sm
            ${i < rows.length - 1 ? 'border-b border-gray-100' : ''}`}>
            <span className="text-gray-500">{row.label}</span>
            <span className={`font-medium ${row.color || 'text-gray-800'}
              ${row.highlight ? (isLong ? 'text-green-700 bg-green-100 px-2 py-0.5 rounded-md' : 'text-red-700 bg-red-100 px-2 py-0.5 rounded-md') : ''}`}>
              {row.value}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}
```

---

### `frontend/src/components/ScoreChart.jsx`

```jsx
import { useEffect, useState } from 'react'
import { LineChart, Line, XAxis, YAxis, ReferenceLine, Tooltip, ResponsiveContainer } from 'recharts'
import api from '../api'

export default function ScoreChart({ ticker }) {
  const [data, setData] = useState([])

  useEffect(() => {
    api.get(`/signals/${ticker}/history?weeks=8`).then(r => {
      setData(r.data.reverse().map(s => ({
        week: new Date(s.week_end).toLocaleDateString('en-IN', { month: 'short', day: 'numeric' }),
        score: parseFloat(s.signal_score?.toFixed(1)),
        label: s.signal_label,
      })))
    }).catch(() => {})
  }, [ticker])

  return (
    <div>
      <h4 className="text-sm font-medium text-gray-700 mb-3">Signal History (8 weeks)</h4>
      <ResponsiveContainer width="100%" height={160}>
        <LineChart data={data} margin={{ top: 4, right: 8, bottom: 0, left: -20 }}>
          <XAxis dataKey="week" tick={{ fontSize: 10 }} />
          <YAxis domain={[-100, 100]} tick={{ fontSize: 10 }} />
          <Tooltip
            contentStyle={{ fontSize: 12, borderRadius: 8 }}
            formatter={(v) => [`${v > 0 ? '+' : ''}${v}`, 'Signal']}
          />
          <ReferenceLine y={30}  stroke="#22c55e" strokeDasharray="3 3" />
          <ReferenceLine y={-30} stroke="#ef4444" strokeDasharray="3 3" />
          <ReferenceLine y={0}   stroke="#9ca3af" strokeWidth={0.5} />
          <Line type="monotone" dataKey="score" stroke="#6366f1" strokeWidth={2}
            dot={{ r: 3, fill: '#6366f1' }} activeDot={{ r: 5 }} />
        </LineChart>
      </ResponsiveContainer>
      <p className="text-xs text-gray-400 mt-1 text-center">Green line = bullish zone · Red = bearish zone</p>
    </div>
  )
}
```

---

### `frontend/src/components/NewsTimeline.jsx`

```jsx
import { useEffect, useState } from 'react'
import api from '../api'

export default function NewsTimeline({ ticker }) {
  const [articles, setArticles] = useState([])

  useEffect(() => {
    api.get(`/signals/${ticker}/news?days=7`).then(r => setArticles(r.data.slice(0, 8))).catch(() => {})
  }, [ticker])

  const scoreColor = (score) => {
    if (score > 0.2) return 'text-green-600 bg-green-50'
    if (score < -0.2) return 'text-red-500 bg-red-50'
    return 'text-gray-500 bg-gray-50'
  }

  return (
    <div>
      <h4 className="text-sm font-medium text-gray-700 mb-3">Recent News</h4>
      <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
        {articles.length === 0 && (
          <p className="text-gray-400 text-xs text-center py-4">No articles found this week</p>
        )}
        {articles.map((a, i) => (
          <a key={i} href={a.url} target="_blank" rel="noreferrer"
            className="flex items-start gap-2 p-2.5 rounded-lg hover:bg-gray-50 transition group">
            <span className={`text-xs font-mono font-medium px-1.5 py-0.5 rounded flex-shrink-0 ${scoreColor(a.sentiment_score)}`}>
              {a.sentiment_score > 0 ? '+' : ''}{a.sentiment_score?.toFixed(2)}
            </span>
            <p className="text-xs text-gray-700 group-hover:text-indigo-600 leading-4 line-clamp-2">{a.title}</p>
          </a>
        ))}
      </div>
    </div>
  )
}
```

---

### `frontend/src/components/WatchlistManager.jsx`

```jsx
import { useState, useEffect } from 'react'
import api from '../api'

export default function WatchlistManager({ onClose }) {
  const [tickers, setTickers] = useState([])
  const [input, setInput] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api.get('/stocks/watchlist').then(r => setTickers(r.data.tickers)).catch(() => {})
  }, [])

  const add = () => {
    const t = input.trim().toUpperCase()
    if (!t) return
    if (tickers.includes(t)) { setError('Already in watchlist'); return }
    setTickers(p => [...p, t])
    setInput('')
    setError('')
  }

  const remove = (t) => setTickers(p => p.filter(x => x !== t))

  const save = async () => {
    setSaving(true)
    try {
      await api.put('/stocks/watchlist', { tickers })
      onClose()
    } catch { setError('Failed to save') }
    finally { setSaving(false) }
  }

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4" onClick={onClose}>
      <div className="bg-white rounded-2xl shadow-xl w-full max-w-md p-6" onClick={e => e.stopPropagation()}>
        <h2 className="text-lg font-semibold text-gray-800 mb-4">Manage Watchlist</h2>
        <p className="text-xs text-gray-500 mb-4">
          Use EODHD format: <code className="bg-gray-100 px-1 rounded">AAPL.US</code>, <code className="bg-gray-100 px-1 rounded">TCS.NSE</code>, <code className="bg-gray-100 px-1 rounded">RELIANCE.NSE</code>
        </p>

        <div className="flex gap-2 mb-4">
          <input value={input} onChange={e => setInput(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && add()}
            placeholder="e.g. INFY.NSE"
            className="flex-1 px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400" />
          <button onClick={add} className="px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm hover:bg-indigo-700">Add</button>
        </div>

        {error && <p className="text-red-500 text-xs mb-3">{error}</p>}

        <div className="flex flex-wrap gap-2 min-h-12 mb-6">
          {tickers.map(t => (
            <span key={t} className="flex items-center gap-1.5 px-3 py-1 bg-indigo-50 border border-indigo-200 rounded-full text-sm text-indigo-700">
              {t}
              <button onClick={() => remove(t)} className="text-indigo-400 hover:text-indigo-600 leading-none">×</button>
            </span>
          ))}
          {tickers.length === 0 && <p className="text-gray-400 text-sm">No tickers added yet</p>}
        </div>

        <div className="flex gap-3">
          <button onClick={onClose} className="flex-1 py-2.5 border border-gray-200 rounded-lg text-sm text-gray-600 hover:bg-gray-50">Cancel</button>
          <button onClick={save} disabled={saving} className="flex-1 py-2.5 bg-indigo-600 text-white rounded-lg text-sm hover:bg-indigo-700 disabled:opacity-60">
            {saving ? 'Saving...' : 'Save Watchlist'}
          </button>
        </div>
      </div>
    </div>
  )
}
```

---

### `frontend/src/components/PipelineStatus.jsx`

```jsx
import { useState } from 'react'
import api from '../api'

export default function PipelineStatus({ onRunComplete }) {
  const [running, setRunning] = useState(false)
  const [lastRun, setLastRun] = useState(null)
  const [message, setMessage] = useState('')

  const trigger = async () => {
    setRunning(true)
    setMessage('Pipeline started...')
    try {
      const { data } = await api.post('/pipeline/run')
      setMessage(data.message)
      // Poll for completion — check status every 10s for up to 5 min
      const interval = setInterval(async () => {
        const { data: status } = await api.get('/pipeline/status')
        if (status.last_run) {
          setLastRun(new Date(status.last_run).toLocaleTimeString())
          setMessage('Pipeline complete ✓')
          setRunning(false)
          onRunComplete?.()
          clearInterval(interval)
        }
      }, 10000)
      setTimeout(() => { clearInterval(interval); setRunning(false) }, 300000)
    } catch (e) {
      setMessage('Failed to start pipeline')
      setRunning(false)
    }
  }

  return (
    <div className="flex items-center gap-2">
      {message && <span className="text-xs text-gray-500">{message}</span>}
      {lastRun && !message && <span className="text-xs text-gray-400">Last run: {lastRun}</span>}
      <button onClick={trigger} disabled={running}
        className="flex items-center gap-1.5 px-3 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-sm transition disabled:opacity-60">
        <span className={running ? 'animate-spin' : ''}>⚙</span>
        {running ? 'Running...' : 'Run Pipeline'}
      </button>
    </div>
  )
}
```

---

## SETUP INSTRUCTIONS FOR CURSOR

After Cursor builds all files above, run these commands in order:

```bash
# 1. Start MongoDB via Docker
docker-compose up mongo -d

# 2. Install backend dependencies
cd backend
pip install -r requirements.txt

# 3. Copy and fill .env with your EODHD key and SMTP credentials
# EODHD_API_KEY=demo  ← use this for AAPL.US, TSLA.US, AMZN.US testing

# 4. Start the backend
uvicorn main:app --reload --port 8000

# 5. In a new terminal, start the frontend
cd frontend
npm install
npm run dev

# 6. Open http://localhost:5173
# 7. Sign up → get OTP in email → login → click "Run Pipeline"
# The first pipeline run downloads FinBERT (~440MB) and processes your watchlist
```

---

## IMPORTANT NOTES FOR CURSOR

1. **FinBERT download**: First pipeline run downloads `ProsusAI/finbert` (~440MB) from HuggingFace automatically. Subsequent runs use local cache. This is expected — no action needed.

2. **EODHD DEMO key**: Works immediately for `AAPL.US`, `TSLA.US`, `AMZN.US`. Register free at eodhd.com to get a real key for Indian stocks like `TCS.NSE`, `RELIANCE.NSE`.

3. **SMTP for OTP**: Use Gmail with an App Password (not your real Gmail password). Go to Google Account → Security → 2FA → App Passwords → generate one. Set it in `.env` as `SMTP_PASSWORD`.

4. **Currency symbol**: The `TradePanel` uses `₹` — change to `$` for US stocks if needed, or make it dynamic based on the exchange suffix (`.US` → `$`, `.NSE` → `₹`).

5. **MongoDB indexes**: Beanie creates all indexes automatically on `init_db()` — no manual setup needed.

6. **All routes are protected** (require JWT) except `/auth/signup`, `/auth/verify-otp`, `/auth/login`, `/auth/resend-otp`, and `/health`.

7. **Pipeline runs nightly at 13:30 UTC (7pm IST)** automatically via APScheduler once the backend is running. It covers all verified users' combined watchlists.

8. **Do not commit `.env`** — add it to `.gitignore` before first commit.
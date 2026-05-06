from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query

from database import Article, User, WeeklySignal
from routers.auth import get_current_user

router = APIRouter(tags=["signals"])


@router.get("/weekly")
async def get_weekly_signals(current_user: User = Depends(get_current_user)):
    out = []
    for ticker in current_user.watchlist:
        sig = await WeeklySignal.find_one(WeeklySignal.ticker == ticker, sort=[("created_at", -1)])
        if sig:
            out.append(sig)
    return out


@router.get("/{ticker}/history")
async def get_signal_history(ticker: str, weeks: int = Query(8, ge=1, le=52), current_user: User = Depends(get_current_user)):
    return await WeeklySignal.find(WeeklySignal.ticker == ticker.upper()).sort(-WeeklySignal.created_at).limit(weeks).to_list()


@router.get("/{ticker}/news")
async def get_ticker_news(ticker: str, days: int = Query(7, ge=1, le=30), current_user: User = Depends(get_current_user)):
    since = datetime.utcnow() - timedelta(days=days)
    return await Article.find(Article.ticker == ticker.upper(), Article.published_at >= since).sort(-Article.published_at).to_list()
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query

from database import Article, User, WeeklySignal
from routers.auth import get_current_user

router = APIRouter(tags=["signals"])


@router.get("/weekly")
async def get_weekly_signals(current_user: User = Depends(get_current_user)):
    results = []
    for ticker in current_user.watchlist:
        sig = await WeeklySignal.find_one(WeeklySignal.ticker == ticker, sort=[("created_at", -1)])
        if sig:
            results.append(sig)
    return results


@router.get("/{ticker}/history")
async def get_signal_history(ticker: str, weeks: int = Query(8, ge=1, le=52), current_user: User = Depends(get_current_user)):
    return await WeeklySignal.find(WeeklySignal.ticker == ticker.upper()).sort(-WeeklySignal.created_at).limit(weeks).to_list()


@router.get("/{ticker}/news")
async def get_ticker_news(ticker: str, days: int = Query(7, ge=1, le=30), current_user: User = Depends(get_current_user)):
    since = datetime.utcnow() - timedelta(days=days)
    return await Article.find(Article.ticker == ticker.upper(), Article.published_at >= since).sort(-Article.published_at).to_list()

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends

from database import StockPrice, User, WeeklySignal
from models.schemas import WatchlistUpdate
from routers.auth import get_current_user

router = APIRouter(tags=["stocks"])


@router.get("/watchlist")
async def get_watchlist(current_user: User = Depends(get_current_user)):
    return {"tickers": current_user.watchlist}


@router.put("/watchlist")
async def update_watchlist(body: WatchlistUpdate, current_user: User = Depends(get_current_user)):
    current_user.watchlist = [t.upper() for t in body.tickers]
    await current_user.save()
    return {"tickers": current_user.watchlist}


@router.get("/{ticker}/signal")
async def get_stock_signal(ticker: str, current_user: User = Depends(get_current_user)):
    signal = await WeeklySignal.find_one(WeeklySignal.ticker == ticker.upper(), sort=[("created_at", -1)])
    if not signal:
        return {"error": "No signal found for this ticker yet. Run the pipeline first."}
    return signal


@router.get("/{ticker}/prices")
async def get_stock_prices(ticker: str, days: int = 30, current_user: User = Depends(get_current_user)):
    since = datetime.utcnow() - timedelta(days=days)
    return await StockPrice.find(StockPrice.ticker == ticker.upper(), StockPrice.date >= since).sort(-StockPrice.date).to_list()
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends

from database import StockPrice, User, WeeklySignal
from models.schemas import WatchlistUpdate
from routers.auth import get_current_user

router = APIRouter(tags=["stocks"])


@router.get("/watchlist")
async def get_watchlist(current_user: User = Depends(get_current_user)):
    return {"tickers": current_user.watchlist}


@router.put("/watchlist")
async def update_watchlist(body: WatchlistUpdate, current_user: User = Depends(get_current_user)):
    current_user.watchlist = [t.upper() for t in body.tickers]
    await current_user.save()
    return {"tickers": current_user.watchlist}


@router.get("/{ticker}/signal")
async def get_stock_signal(ticker: str, current_user: User = Depends(get_current_user)):
    signal = await WeeklySignal.find_one(WeeklySignal.ticker == ticker.upper(), sort=[("created_at", -1)])
    if not signal:
        return {"error": "No signal found for this ticker yet. Run the pipeline first."}
    return signal


@router.get("/{ticker}/prices")
async def get_stock_prices(ticker: str, days: int = 30, current_user: User = Depends(get_current_user)):
    since = datetime.utcnow() - timedelta(days=days)
    prices = await StockPrice.find(StockPrice.ticker == ticker.upper(), StockPrice.date >= since).sort(-StockPrice.date).to_list()
    return prices

import logging
from datetime import datetime, timedelta

from database import Article, StockPrice, WeeklySignal
from services.aggregator import aggregate_weekly
from services.eodhd_client import fetch_eod_prices, fetch_ltp, fetch_news
from services.scoring import article_score, recency_score, relevance_score
from services.sentiment_engine import score_text
from services.signal_classifier import classify
from services.trade_recommender import build_recommendation, calculate_atr

log = logging.getLogger(__name__)


async def run_pipeline_for_tickers(tickers: list[str]):
    for ticker in tickers:
        try:
            raw_articles = fetch_news(ticker, days_back=7)
            for art in raw_articles:
                if await Article.find_one(Article.id == art["id"]):
                    continue
                sent = score_text(art["title"])
                rel = relevance_score(art["title"], ticker, art["url"])
                rec = recency_score(art["published_at"])
                await Article(id=art["id"], ticker=ticker, title=art["title"], url=art["url"], published_at=art["published_at"], sentiment_score=sent, relevance_score=rel, recency_score=rec, article_score=article_score(sent, rel, rec)).insert()
            since = datetime.utcnow() - timedelta(days=7)
            week_articles = await Article.find(Article.ticker == ticker, Article.published_at >= since).to_list()
            agg = aggregate_weekly([{"article_score": a.article_score, "relevance_score": a.relevance_score, "recency_score": a.recency_score} for a in week_articles])
            clf = classify(agg["signal_score"], agg["article_count"])
            ltp = fetch_ltp(ticker)
            prices = fetch_eod_prices(ticker, days_back=20)
            for p in prices:
                date = datetime.strptime(p["date"], "%Y-%m-%d")
                if not await StockPrice.find_one(StockPrice.ticker == ticker, StockPrice.date == date):
                    await StockPrice(ticker=ticker, date=date, open=p["open"], high=p["high"], low=p["low"], close=p["close"], volume=p["volume"]).insert()
            trade = build_recommendation(ltp, calculate_atr(prices), {**clf, "signal_score": agg["signal_score"]})
            await WeeklySignal(ticker=ticker, week_start=since, week_end=datetime.utcnow(), signal_score=agg["signal_score"], signal_label=clf["label"], confidence=clf["confidence"], article_count=agg["article_count"], trade=trade).insert()
        except Exception as exc:
            log.error("Failed on %s: %s", ticker, exc, exc_info=True)
import logging
from datetime import datetime, timedelta

from database import Article, StockPrice, WeeklySignal
from services.aggregator import aggregate_weekly
from services.eodhd_client import fetch_eod_prices, fetch_ltp, fetch_news
from services.scoring import article_score, recency_score, relevance_score
from services.sentiment_engine import score_text
from services.signal_classifier import classify
from services.trade_recommender import build_recommendation, calculate_atr

log = logging.getLogger(__name__)


async def run_pipeline_for_tickers(tickers: list[str]):
    log.info("Pipeline started for %s tickers", len(tickers))
    for ticker in tickers:
        try:
            raw_articles = fetch_news(ticker, days_back=7)
            for art in raw_articles:
                if await Article.find_one(Article.id == art["id"]):
                    continue
                sent = score_text(art["title"])
                rel = relevance_score(art["title"], ticker, art["url"])
                rec = recency_score(art["published_at"])
                score = article_score(sent, rel, rec)
                await Article(id=art["id"], ticker=ticker, title=art["title"], url=art["url"], published_at=art["published_at"], sentiment_score=sent, relevance_score=rel, recency_score=rec, article_score=score).insert()
            since = datetime.utcnow() - timedelta(days=7)
            week_articles = await Article.find(Article.ticker == ticker, Article.published_at >= since).to_list()
            agg = aggregate_weekly([{"article_score": a.article_score, "relevance_score": a.relevance_score, "recency_score": a.recency_score} for a in week_articles])
            clf = classify(agg["signal_score"], agg["article_count"])
            ltp = fetch_ltp(ticker)
            prices = fetch_eod_prices(ticker, days_back=20)
            for p in prices:
                date = datetime.strptime(p["date"], "%Y-%m-%d")
                if not await StockPrice.find_one(StockPrice.ticker == ticker, StockPrice.date == date):
                    await StockPrice(ticker=ticker, date=date, open=p["open"], high=p["high"], low=p["low"], close=p["close"], volume=p["volume"]).insert()
            atr = calculate_atr(prices)
            trade = build_recommendation(ltp, atr, {**clf, "signal_score": agg["signal_score"]})
            await WeeklySignal(ticker=ticker, week_start=since, week_end=datetime.utcnow(), signal_score=agg["signal_score"], signal_label=clf["label"], confidence=clf["confidence"], article_count=agg["article_count"], trade=trade).insert()
        except Exception as exc:
            log.error("Failed on %s: %s", ticker, exc, exc_info=True)
    log.info("Pipeline complete")

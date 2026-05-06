from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from config import PIPELINE_HOUR_UTC, PIPELINE_MINUTE_UTC

scheduler = AsyncIOScheduler()


def start_scheduler():
    from database import User
    from services.pipeline import run_pipeline_for_tickers

    async def nightly_job():
        users = await User.find(User.is_verified == True).to_list()
        tickers = list({t for u in users for t in u.watchlist})
        if tickers:
            await run_pipeline_for_tickers(tickers)

    scheduler.add_job(
        nightly_job,
        trigger=CronTrigger(hour=PIPELINE_HOUR_UTC, minute=PIPELINE_MINUTE_UTC),
        id="nightly_pipeline",
        replace_existing=True,
    )
    if not scheduler.running:
        scheduler.start()
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from config import PIPELINE_HOUR_UTC, PIPELINE_MINUTE_UTC

log = logging.getLogger(__name__)


scheduler = AsyncIOScheduler()


def start_scheduler():
    from database import User
    from services.pipeline import run_pipeline_for_tickers

    async def nightly_job():
        users = await User.find(User.is_verified == True).to_list()
        all_tickers = list({t for u in users for t in u.watchlist})
        if all_tickers:
            await run_pipeline_for_tickers(all_tickers)

    scheduler.add_job(nightly_job, trigger=CronTrigger(hour=PIPELINE_HOUR_UTC, minute=PIPELINE_MINUTE_UTC), id="nightly_pipeline", replace_existing=True)
    if not scheduler.running:
        scheduler.start()

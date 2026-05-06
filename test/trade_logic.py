# trade_logic.py
import pandas as pd
from config import (
    WEEK_START, WEEK_END, SENTIMENT_THRESHOLD,
    TOTAL_CAPITAL, STOP_LOSS_PCT, TARGET_PCT
)

def backtest_week(sentiment_df, price_dfs, tickers):
    results = []
    if not tickers:
        return pd.DataFrame()

    allocation_per_ticker = TOTAL_CAPITAL / len(tickers)
    ws = pd.to_datetime(WEEK_START)
    we = pd.to_datetime(WEEK_END)

    for ticker in tickers:
        t = ticker.upper()

        # sentiment rows for this ticker inside decision week
        s = sentiment_df[sentiment_df["ticker"] == t]
        if s.empty:
            continue
        week_sent = s[(s["date"] >= ws) & (s["date"] <= we)]
        if week_sent.empty:
            continue

        sentiment_score = float(week_sent["sentiment"].mean())
        article_count = int(week_sent["article_count"].sum())

        if sentiment_score < SENTIMENT_THRESHOLD:
            continue

        price_df = price_dfs.get(t)
        if price_df is None or price_df.empty:
            continue

        # current week daily rows
        week_data = price_df[(price_df["date"] >= ws) & (price_df["date"] <= we)]
        if week_data.empty:
            continue
        week_open = float(week_data.iloc[0]["open"])
        week_high = float(week_data["high"].max()) if "high" in week_data.columns else float(week_open)
        week_low  = float(week_data["low"].min()) if "low" in week_data.columns else float(week_open)
        week_close= float(week_data.iloc[-1]["close"])

        # next week rows (strictly after WEEK_END)
        next_ws = we + pd.Timedelta(days=1)
        next_we = we + pd.Timedelta(days=7)
        next_week_data = price_df[(price_df["date"] >= next_ws) & (price_df["date"] <= next_we)]

        # if next-week data missing, skip entry (can't enter without next_week_open)
        if next_week_data.empty:
            continue

        next_week_open = float(next_week_data.iloc[0]["open"])
        next_week_high = float(next_week_data["high"].max()) if "high" in next_week_data.columns else float(next_week_open)
        next_week_low  = float(next_week_data["low"].min()) if "low" in next_week_data.columns else float(next_week_open)
        next_week_close= float(next_week_data.iloc[-1]["close"])

        # --- ENTRY at next_week_open ---
        entry_price = next_week_open
        target_price = entry_price * (1 + TARGET_PCT)
        stop_price = entry_price * (1 - STOP_LOSS_PCT)

        # Determine exit by scanning next week's high/low/close (conservative tie -> stop first)
        exit_reason = "WeekClose"
        exit_price = next_week_close  # default

        if next_week_low <= stop_price:
            exit_price = stop_price
            exit_reason = "StopLoss"
        elif next_week_high >= target_price:
            exit_price = target_price
            exit_reason = "TargetHit"
        # otherwise exit at next_week_close

        pnl_pct = (exit_price - entry_price) / entry_price
        pnl_amt = pnl_pct * allocation_per_ticker

        results.append({
            "ticker": t,
            "week_start": ws.strftime("%Y-%m-%d"),
            "week_end": we.strftime("%Y-%m-%d"),
            "sentiment_score": round(sentiment_score, 6),
            "article_count": article_count,
            "week_open": round(week_open, 6),
            "week_high": round(week_high, 6),
            "week_low": round(week_low, 6),
            "week_close": round(week_close, 6),
            "next_week_open": round(next_week_open, 6),
            "next_week_high": round(next_week_high, 6),
            "next_week_low": round(next_week_low, 6),
            "next_week_close": round(next_week_close, 6),
            "allocation": round(allocation_per_ticker, 2),
            "entry_price": round(entry_price, 6),
            "target_price": round(target_price, 6),
            "stop_price": round(stop_price, 6),
            "exit_price": round(exit_price, 6),
            "pnl_pct": round(pnl_pct, 6),
            "pnl_amt": round(pnl_amt, 2),
            "exit_reason": exit_reason
        })

    return pd.DataFrame(results)

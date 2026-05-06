import pandas as pd
from config import TICKERS, WEEK_START, WEEK_END, CSV_FILE, TXT_FILE, API_KEY, TOTAL_CAPITAL
from data_fetcher import fetch_sentiment, fetch_prices
from trade_logic import backtest_week
from report_writer import write_csv, write_txt

def main():
    print("[*] Running weekly backtest...")
    #fetch sentiment for all tickers in the decision window
    sentiment_df = fetch_sentiment(TICKERS, WEEK_START, WEEK_END, API_KEY)
    print("[*] Sentiment columns:", list(sentiment_df.columns))
    if not sentiment_df.empty:
        print(sentiment_df.head(8))

    if sentiment_df.empty:
        print("[x] No sentiment data. Exiting.")
        return

    #fetch prices for each ticker: request broader window (week + next week)
    price_dfs = {}
    start_fetch = pd.to_datetime(WEEK_START) - pd.Timedelta(days=3)
    end_fetch = pd.to_datetime(WEEK_END) + pd.Timedelta(days=14)

    for t in TICKERS:
        price_dfs[t] = fetch_prices(t, start_fetch.strftime("%Y-%m-%d"), end_fetch.strftime("%Y-%m-%d"), API_KEY)

    #run weekly backtest
    trades_df = backtest_week(sentiment_df, price_dfs, TICKERS)
    if trades_df.empty:
        print(" No trades executed for given week.")
        return

    #save outputs
    write_csv(trades_df, CSV_FILE)
    write_txt(trades_df, TXT_FILE, TOTAL_CAPITAL)
    print("[Done]")

if __name__ == "__main__":
    main()

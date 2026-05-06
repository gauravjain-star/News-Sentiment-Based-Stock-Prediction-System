import requests
import pandas as pd
from config import API_KEY

def fetch_sentiment(tickers, start_date, end_date, api_key=API_KEY):
    """
    Returns DataFrame with columns ['ticker','date','sentiment','article_count'].
    """
    if not tickers:
        return pd.DataFrame(columns=["ticker","date","sentiment","article_count"])

    url = (
        f"https://eodhd.com/api/sentiments?"
        f"s={','.join(tickers)}&from={start_date}&to={end_date}"
        f"&api_token={api_key}&fmt=json"
    )

    try:
        r = requests.get(url, timeout=20)
    except Exception as e:
        print(f"[x] Sentiment request failed: {e}")
        return pd.DataFrame(columns=["ticker","date","sentiment","article_count"])

    if r.status_code != 200:
        print(f"[x] Failed fetching sentiment: HTTP {r.status_code}")
        return pd.DataFrame(columns=["ticker","date","sentiment","article_count"])

    try:
        raw = r.json()
    except Exception as e:
        print(f"[x] JSON decode error for sentiment: {e}")
        return pd.DataFrame(columns=["ticker","date","sentiment","article_count"])

    rows = []
    # raw expected mapping: ticker -> list of items
    for ticker, items in raw.items():
        if not items:
            continue
        for it in items:
            rows.append({
                "ticker": ticker.upper(),
                "date": it.get("date"),
                "sentiment": it.get("normalized", 0),
                "article_count": it.get("count", 0)
            })

    df = pd.DataFrame(rows)
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
    else:
        df = pd.DataFrame(columns=["ticker","date","sentiment","article_count"])
    return df


def fetch_prices(ticker, start_date, end_date, api_key=API_KEY):
    """
    Returns daily OHLC DataFrame with columns ['date','open','high','low','close'] sorted ascending.
    """
    url = (
        f"https://eodhd.com/api/eod/{ticker}?"
        f"from={start_date}&to={end_date}&period=d"
        f"&api_token={api_key}&fmt=json"
    )
    try:
        r = requests.get(url, timeout=20)
    except Exception as e:
        print(f"[x] Price request failed for {ticker}: {e}")
        return pd.DataFrame()

    if r.status_code != 200:
        print(f"[x] Failed fetching prices for {ticker}: HTTP {r.status_code}")
        return pd.DataFrame()

    try:
        raw = r.json()
    except Exception as e:
        print(f"[x] JSON decode error for prices {ticker}: {e}")
        return pd.DataFrame()

    if not raw:
        return pd.DataFrame()

    df = pd.DataFrame(raw)
    if "date" not in df.columns:
        return pd.DataFrame()

    df["date"] = pd.to_datetime(df["date"])
    cols = ["date","open","high","low","close"]
    existing = [c for c in cols if c in df.columns]
    df = df[existing].sort_values("date").reset_index(drop=True)
    return df

import pandas as pd
from config import TOTAL_CAPITAL

def write_csv(df, filename):
    columns = [
        "ticker","week_start","week_end","sentiment_score","article_count",
        "week_open","week_high","week_low","week_close",
        "next_week_open","next_week_high","next_week_low","next_week_close",
        "allocation","entry_price","target_price","stop_price","exit_price",
        "pnl_pct","pnl_amt","exit_reason"
    ]
    cols = [c for c in columns if c in df.columns]
    df[cols].to_csv(filename, index=False)
    print(f"[*] CSV report written to {filename}")

def write_txt(df, filename, total_capital=TOTAL_CAPITAL):
    if df.empty:
        with open(filename, "w") as f:
            f.write("No trades executed for this week.\n")
        print(f"[*] TXT summary written to {filename}")
        return

    max_profit = df["pnl_amt"].max()
    max_loss = df["pnl_amt"].min()
    avg_profit = df[df["pnl_amt"] > 0]["pnl_amt"].mean() if not df[df["pnl_amt"] > 0].empty else 0.0
    avg_loss = df[df["pnl_amt"] < 0]["pnl_amt"].mean() if not df[df["pnl_amt"] < 0].empty else 0.0
    total_pnl = df["pnl_amt"].sum()
    return_pct = (total_pnl / total_capital) * 100.0

    trades_taken = len(df)
    winners = int((df["pnl_amt"] > 0).sum())
    losers = int((df["pnl_amt"] < 0).sum())
    win_rate = (winners / trades_taken * 100.0) if trades_taken > 0 else 0.0

    starting_capital = total_capital
    ending_capital = starting_capital + total_pnl
    net_change = total_pnl

    with open(filename, "w") as f:
        f.write("Weekly Summary Report\n")
        f.write(f"Week Start  : {df['week_start'].iloc[0]}\n")
        f.write(f"Week End    : {df['week_end'].iloc[0]}\n")
        f.write(f"Total PnL   : {total_pnl:.2f}\n")
        f.write(f"Max Profit  : {max_profit:.2f}\n")
        f.write(f"Max Loss    : {max_loss:.2f}\n")
        f.write(f"Avg Profit  : {avg_profit:.2f}\n")
        f.write(f"Avg Loss    : {avg_loss:.2f}\n\n")

        f.write("Portfolio Performance\n")
        f.write(f"Starting Capital : {starting_capital:.2f}\n")
        f.write(f"Ending Capital   : {ending_capital:.2f}\n")
        f.write(f"Net Change       : {net_change:+.2f}\n")
        f.write(f"Return %         : {return_pct:+.4f}%\n\n")

        f.write(f"Trades Taken     : {trades_taken}\n")
        f.write(f"Winning Trades   : {winners}\n")
        f.write(f"Losing Trades    : {losers}\n")
        f.write(f"Win Rate         : {win_rate:.1f}%\n")

    print(f"[*] TXT summary written to {filename}")

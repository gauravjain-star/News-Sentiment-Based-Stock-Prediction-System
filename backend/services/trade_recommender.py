from config import ATR_PERIOD, KELLY_FRACTION, MAX_POSITION_PCT, STOP_LOSS_ATR_MULTIPLIER, TARGET_ATR_MULTIPLIER


def calculate_atr(prices: list[dict]) -> float:
    if len(prices) < 2:
        return 0.0
    trs = []
    for i in range(1, min(ATR_PERIOD + 1, len(prices))):
        h, l, pc = prices[i]["high"], prices[i]["low"], prices[i - 1]["close"]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    return round(sum(trs) / len(trs), 4) if trs else 0.0


def build_recommendation(ltp: float, atr14: float, signal: dict) -> dict:
    if signal["label"] == "Neutral":
        return {"direction": "NO TRADE", "reason": "Signal in neutral zone (-30 to +30)"}
    score = signal["signal_score"]
    buffer_pct = min(abs(score) / 100 * 0.015, 0.015)
    if signal["label"] == "Bullish":
        entry = round(ltp * (1 - buffer_pct), 2)
        stop_loss = round(entry - STOP_LOSS_ATR_MULTIPLIER * atr14, 2)
        target = round(entry + TARGET_ATR_MULTIPLIER * atr14, 2)
        direction = "LONG"
    else:
        entry = round(ltp * (1 + buffer_pct), 2)
        stop_loss = round(entry + STOP_LOSS_ATR_MULTIPLIER * atr14, 2)
        target = round(entry - TARGET_ATR_MULTIPLIER * atr14, 2)
        direction = "SHORT"
    risk = abs(entry - stop_loss)
    reward = abs(target - entry)
    rr = round(reward / risk, 2) if risk else 0
    win_rate = {"High": 0.60, "Medium": 0.52, "Low": 0.48}.get(signal["confidence"], 0.50)
    odds = rr if rr > 0 else 1
    kelly = max((win_rate - (1 - win_rate) / odds) * KELLY_FRACTION, 0)
    pos_pct = round(min(kelly, MAX_POSITION_PCT) * 100, 2)
    return {"direction": direction, "entry_price": entry, "target_price": target, "stop_loss": stop_loss, "risk_reward_ratio": rr, "position_size_pct": pos_pct, "atr14": atr14, "ltp": ltp}
from config import ATR_PERIOD, KELLY_FRACTION, MAX_POSITION_PCT, STOP_LOSS_ATR_MULTIPLIER, TARGET_ATR_MULTIPLIER


def calculate_atr(prices: list[dict]) -> float:
    if len(prices) < 2:
        return 0.0
    trs = []
    for i in range(1, min(ATR_PERIOD + 1, len(prices))):
        h, l, pc = prices[i]["high"], prices[i]["low"], prices[i - 1]["close"]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    return round(sum(trs) / len(trs), 4) if trs else 0.0


def build_recommendation(ltp: float, atr14: float, signal: dict) -> dict:
    label = signal["label"]
    score = signal["signal_score"]
    if label == "Neutral":
        return {"direction": "NO TRADE", "reason": "Signal in neutral zone (-30 to +30)"}
    buffer_pct = min(abs(score) / 100 * 0.015, 0.015)
    if label == "Bullish":
        entry = round(ltp * (1 - buffer_pct), 2)
        stop_loss = round(entry - STOP_LOSS_ATR_MULTIPLIER * atr14, 2)
        target = round(entry + TARGET_ATR_MULTIPLIER * atr14, 2)
        direction = "LONG"
    else:
        entry = round(ltp * (1 + buffer_pct), 2)
        stop_loss = round(entry + STOP_LOSS_ATR_MULTIPLIER * atr14, 2)
        target = round(entry - TARGET_ATR_MULTIPLIER * atr14, 2)
        direction = "SHORT"
    risk = abs(entry - stop_loss)
    reward = abs(target - entry)
    rr = round(reward / risk, 2) if risk else 0
    win_rate = {"High": 0.60, "Medium": 0.52, "Low": 0.48}.get(signal["confidence"], 0.50)
    odds = rr if rr > 0 else 1
    kelly = max((win_rate - (1 - win_rate) / odds) * KELLY_FRACTION, 0)
    pos_pct = round(min(kelly, MAX_POSITION_PCT) * 100, 2)
    return {"direction": direction, "entry_price": entry, "target_price": target, "stop_loss": stop_loss, "risk_reward_ratio": rr, "position_size_pct": pos_pct, "atr14": atr14, "ltp": ltp}

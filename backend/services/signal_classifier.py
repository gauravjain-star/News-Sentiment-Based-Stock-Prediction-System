from config import BEARISH_THRESHOLD, BULLISH_THRESHOLD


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
from config import BEARISH_THRESHOLD, BULLISH_THRESHOLD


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

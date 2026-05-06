import statistics


def aggregate_weekly(articles: list[dict]) -> dict:
    if not articles:
        return {"signal_score": 0.0, "article_count": 0}
    scores = [a["article_score"] for a in articles]
    if len(scores) >= 3:
        mean = statistics.mean(scores)
        stdev = statistics.stdev(scores)
        scores = [max(min(s, mean + 2 * stdev), mean - 2 * stdev) for s in scores]
    weights = [a["relevance_score"] * a["recency_score"] for a in articles]
    total_w = sum(weights) or 1.0
    weighted_avg = sum(s * w for s, w in zip(scores, weights)) / total_w
    return {"signal_score": round(max(-100, min(100, weighted_avg * 100)), 2), "article_count": len(articles)}
import statistics


def aggregate_weekly(articles: list[dict]) -> dict:
    if not articles:
        return {"signal_score": 0.0, "article_count": 0}
    scores = [a["article_score"] for a in articles]
    if len(scores) >= 3:
        mean = statistics.mean(scores)
        stdev = statistics.stdev(scores)
        scores = [max(min(s, mean + 2 * stdev), mean - 2 * stdev) for s in scores]
    weights = [a["relevance_score"] * a["recency_score"] for a in articles]
    total_w = sum(weights) or 1.0
    weighted_avg = sum(s * w for s, w in zip(scores, weights)) / total_w
    signal_score = round(max(-100, min(100, weighted_avg * 100)), 2)
    return {"signal_score": signal_score, "article_count": len(articles)}

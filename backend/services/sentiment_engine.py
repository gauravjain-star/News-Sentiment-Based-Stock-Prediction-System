_pipe = None


def _load_model():
    global _pipe
    if _pipe is None:
        import torch
        from transformers import pipeline as hf_pipeline

        _pipe = hf_pipeline(
            "sentiment-analysis",
            model="ProsusAI/finbert",
            tokenizer="ProsusAI/finbert",
            device=0 if torch.cuda.is_available() else -1,
            truncation=True,
            max_length=512,
        )
    return _pipe


def score_text(text: str) -> float:
    pipe = _load_model()
    results = pipe(text[:512], top_k=3)
    scores = {r["label"].lower(): r["score"] for r in results}
    return round(scores.get("positive", 0.0) - scores.get("negative", 0.0), 4)

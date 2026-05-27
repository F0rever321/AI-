from src.data.schemas import IndicatorSnapshot, SentimentResult
from src.scoring.base import BaseScorer, clamp_score


class SentimentScorer(BaseScorer):
    """
    Scores market sentiment on a 0-100 scale.

    Four signals:
      - Average sentiment:        40%
      - Sentiment trend:          30%
      - News volume:              20%
      - Positive keyword ratio:   10%
    """

    _WEIGHTS = {
        "avg": 0.40,
        "trend": 0.30,
        "volume": 0.20,
        "positive_ratio": 0.10,
    }

    def score(self, s: IndicatorSnapshot) -> tuple[float, dict]:
        sent = s.sentiment
        detail = {}
        total = 0.0

        avg_score = self._score_avg(sent)
        detail["avg"] = {"score": avg_score, "weight": self._WEIGHTS["avg"]}
        total += avg_score * self._WEIGHTS["avg"]

        trend_score = self._score_trend(sent)
        detail["trend"] = {"score": trend_score, "weight": self._WEIGHTS["trend"]}
        total += trend_score * self._WEIGHTS["trend"]

        vol_score = self._score_volume(sent)
        detail["volume"] = {"score": vol_score, "weight": self._WEIGHTS["volume"]}
        total += vol_score * self._WEIGHTS["volume"]

        pr_score = self._score_positive_ratio(sent)
        detail["positive_ratio"] = {"score": pr_score, "weight": self._WEIGHTS["positive_ratio"]}
        total += pr_score * self._WEIGHTS["positive_ratio"]

        return clamp_score(round(total, 2)), detail

    def _score_avg(self, sent: SentimentResult) -> float:
        """Map 0-1 average sentiment to 0-100."""
        if sent.news_count == 0:
            return 50.0
        return clamp_score(sent.avg_sentiment * 100)

    def _score_trend(self, sent: SentimentResult) -> float:
        trend = sent.sentiment_trend
        if trend == "improving":
            return 80.0
        if trend == "deteriorating":
            return 20.0
        return 50.0

    def _score_volume(self, sent: SentimentResult) -> float:
        """Higher news volume amplifies whatever sentiment direction we have."""
        n = sent.news_count
        if n == 0:
            return 50.0
        if n > 15:
            return 75.0
        if n > 8:
            return 60.0
        if n > 3:
            return 50.0
        return 35.0

    def _score_positive_ratio(self, sent: SentimentResult) -> float:
        return clamp_score(sent.positive_ratio * 100)

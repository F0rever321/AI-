from src.data.schemas import IndicatorSnapshot
from src.scoring.base import clamp_score
from src.scoring.fundamental_scorer import FundamentalScorer
from src.scoring.sentiment_scorer import SentimentScorer
from src.scoring.technical_scorer import TechnicalScorer


class ScoreAggregator:
    """Runs all three scorers and computes a weighted composite."""

    def __init__(
        self,
        w_tech: float = 0.40,
        w_fund: float = 0.35,
        w_sent: float = 0.25,
    ):
        self.w_tech = w_tech
        self.w_fund = w_fund
        self.w_sent = w_sent
        self.tech_scorer = TechnicalScorer()
        self.fund_scorer = FundamentalScorer()
        self.sent_scorer = SentimentScorer()

    def score(self, snapshot: IndicatorSnapshot) -> dict:
        tech_score, tech_detail = self.tech_scorer.score(snapshot)
        fund_score, fund_detail = self.fund_scorer.score(snapshot)
        sent_score, sent_detail = self.sent_scorer.score(snapshot)

        overall = (
            self.w_tech * tech_score
            + self.w_fund * fund_score
            + self.w_sent * sent_score
        )

        return {
            "overall_score": clamp_score(round(overall, 2)),
            "technical_score": tech_score,
            "fundamental_score": fund_score,
            "sentiment_score": sent_score,
            "technical_detail": tech_detail,
            "fundamental_detail": fund_detail,
            "sentiment_detail": sent_detail,
        }

from datetime import date

from src.data.schemas import FinancialIndicators, IndicatorSnapshot, SentimentResult
from src.scoring.aggregator import ScoreAggregator
from src.scoring.base import clamp_score
from src.scoring.fundamental_scorer import FundamentalScorer
from src.scoring.technical_scorer import TechnicalScorer


def _snapshot(**overrides) -> IndicatorSnapshot:
    defaults = {
        "symbol": "000001", "name": "测试", "date": date.today(),
        "latest_price": 15.0,
        "ma5": 14.5, "ma10": 14.0, "ma20": 13.0, "ma60": 12.0,
        "macd_dif": 0.5, "macd_dea": 0.3, "macd_hist": 0.4,
        "rsi": 55.0,
        "kdj_k": 60.0, "kdj_d": 55.0, "kdj_j": 70.0,
        "bb_upper": 16.0, "bb_middle": 14.0, "bb_lower": 12.0,
        "volume_ma5": 5_000_000, "volume_ma20": 4_000_000, "latest_volume": 6_000_000,
        "financial": FinancialIndicators(
            symbol="000001",
            pe_ttm=12.0, pb=1.8, roe=22.0,
            revenue_yoy=25.0, profit_yoy=30.0, debt_ratio=40.0,
        ),
        "sentiment": SentimentResult(
            symbol="000001",
            avg_sentiment=0.65, sentiment_trend="improving",
            news_count=12, positive_ratio=0.7,
        ),
    }
    defaults.update(overrides)
    return IndicatorSnapshot(**defaults)


class TestTechnicalScorer:
    def test_score_range(self):
        s = _snapshot()
        score, detail = TechnicalScorer().score(s)
        assert 0 <= score <= 100
        # Bullish MA alignment + good indicators should score well
        assert score > 50

    def test_bearish_scores_low(self):
        s = _snapshot(
            ma5=12.0, ma10=12.5, ma20=13.0, ma60=13.5,  # bearish alignment
            macd_dif=-0.5, macd_dea=-0.3, macd_hist=-0.4,
            rsi=85.0,  # overbought
            kdj_k=30.0, kdj_d=40.0, kdj_j=10.0,
            bb_upper=16.0, bb_middle=14.0, bb_lower=12.0, latest_price=16.2,  # above upper
        )
        score, detail = TechnicalScorer().score(s)
        assert score < 50


class TestFundamentalScorer:
    def test_score_range(self):
        s = _snapshot()
        score, detail = FundamentalScorer().score(s)
        assert 0 <= score <= 100

    def test_high_debt_penalty(self):
        s_good = _snapshot()
        score_good, _ = FundamentalScorer().score(s_good)

        s_bad = _snapshot()
        s_bad.financial.debt_ratio = 85.0  # high debt
        score_bad, _ = FundamentalScorer().score(s_bad)

        assert score_bad < score_good


class TestAggregator:
    def test_all_scores_in_range(self):
        s = _snapshot()
        agg = ScoreAggregator()
        scores = agg.score(s)
        assert 0 <= scores["overall_score"] <= 100
        assert 0 <= scores["technical_score"] <= 100
        assert 0 <= scores["fundamental_score"] <= 100
        assert 0 <= scores["sentiment_score"] <= 100


class TestClampScore:
    def test_clamp(self):
        assert clamp_score(150) == 100
        assert clamp_score(-10) == 0
        assert clamp_score(50) == 50
        assert clamp_score(0) == 0
        assert clamp_score(100) == 100

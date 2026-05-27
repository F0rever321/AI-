from src.data.schemas import FinancialIndicators, IndicatorSnapshot
from src.scoring.base import BaseScorer, clamp_score


class FundamentalScorer(BaseScorer):
    """
    Scores fundamentals on a 0-100 scale.

    Six metrics:
      - PE relative:      20%
      - PB relative:      15%
      - ROE:              25%
      - Revenue growth:   20%
      - Profit growth:    20%
      - Debt ratio:       acts as penalty multiplier (not additive)
    """

    _WEIGHTS = {
        "pe": 0.20,
        "pb": 0.15,
        "roe": 0.25,
        "revenue": 0.20,
        "profit": 0.20,
    }

    def score(self, s: IndicatorSnapshot) -> tuple[float, dict]:
        f = s.financial
        detail = {}
        total = 0.0

        pe_score = self._score_pe(f)
        detail["pe"] = {"score": pe_score, "weight": self._WEIGHTS["pe"]}
        total += pe_score * self._WEIGHTS["pe"]

        pb_score = self._score_pb(f)
        detail["pb"] = {"score": pb_score, "weight": self._WEIGHTS["pb"]}
        total += pb_score * self._WEIGHTS["pb"]

        roe_score = self._score_roe(f)
        detail["roe"] = {"score": roe_score, "weight": self._WEIGHTS["roe"]}
        total += roe_score * self._WEIGHTS["roe"]

        rev_score = self._score_growth(f.revenue_yoy)
        detail["revenue_growth"] = {"score": rev_score, "weight": self._WEIGHTS["revenue"]}
        total += rev_score * self._WEIGHTS["revenue"]

        prof_score = self._score_growth(f.profit_yoy)
        detail["profit_growth"] = {"score": prof_score, "weight": self._WEIGHTS["profit"]}
        total += prof_score * self._WEIGHTS["profit"]

        # Debt ratio penalty
        debt_mult = self._debt_multiplier(f.debt_ratio)
        detail["debt"] = {"ratio": f.debt_ratio, "multiplier": debt_mult}
        total *= debt_mult

        return clamp_score(round(total, 2)), detail

    def _score_pe(self, f: FinancialIndicators) -> float:
        if f.pe_ttm is None:
            return 50.0
        pe = f.pe_ttm
        if pe <= 0:
            return 20.0  # negative earnings
        if pe <= 15:
            return 85.0
        if pe <= 25:
            return 70.0
        if pe <= 40:
            return 50.0
        if pe <= 60:
            return 35.0
        return 15.0

    def _score_pb(self, f: FinancialIndicators) -> float:
        if f.pb is None:
            return 50.0
        pb = f.pb
        if pb <= 0:
            return 30.0
        if pb <= 1.5:
            return 80.0
        if pb <= 3:
            return 65.0
        if pb <= 5:
            return 45.0
        if pb <= 10:
            return 25.0
        return 10.0

    def _score_roe(self, f: FinancialIndicators) -> float:
        if f.roe is None:
            return 50.0
        roe = f.roe
        if roe > 30:
            return 95.0
        if roe > 20:
            return 85.0
        if roe > 15:
            return 70.0
        if roe > 10:
            return 55.0
        if roe > 5:
            return 35.0
        if roe > 0:
            return 20.0
        return 5.0

    def _score_growth(self, g: float | None) -> float:
        if g is None:
            return 50.0
        if g > 50:
            return 90.0
        if g > 20:
            return 75.0
        if g > 10:
            return 60.0
        if g > 0:
            return 45.0
        if g > -10:
            return 25.0
        return 10.0

    def _debt_multiplier(self, debt: float | None) -> float:
        """High debt reduces the overall fundamental score (0.5x – 1.0x)."""
        if debt is None:
            return 1.0
        if debt > 80:
            return 0.5
        if debt > 60:
            return 0.7
        if debt > 40:
            return 0.85
        return 1.0

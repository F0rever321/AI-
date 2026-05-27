from src.data.schemas import IndicatorSnapshot
from src.scoring.base import BaseScorer, clamp_score


class TechnicalScorer(BaseScorer):
    """
    Scores the technical picture on a 0-100 scale.

    Six signals, each contributing a weighted sub-score:
      - MA alignment:     20%
      - MACD:             20%
      - RSI:              15%
      - KDJ:              15%
      - Bollinger Bands:  15%
      - Volume-Price:     15%
    """

    _WEIGHTS = {
        "ma": 0.20,
        "macd": 0.20,
        "rsi": 0.15,
        "kdj": 0.15,
        "boll": 0.15,
        "volume": 0.15,
    }

    def score(self, s: IndicatorSnapshot) -> tuple[float, dict]:
        detail = {}
        total = 0.0

        ma_score = self._score_ma(s)
        detail["ma"] = {"score": ma_score, "weight": self._WEIGHTS["ma"]}
        total += ma_score * self._WEIGHTS["ma"]

        macd_score = self._score_macd(s)
        detail["macd"] = {"score": macd_score, "weight": self._WEIGHTS["macd"]}
        total += macd_score * self._WEIGHTS["macd"]

        rsi_score = self._score_rsi(s)
        detail["rsi"] = {"score": rsi_score, "weight": self._WEIGHTS["rsi"]}
        total += rsi_score * self._WEIGHTS["rsi"]

        kdj_score = self._score_kdj(s)
        detail["kdj"] = {"score": kdj_score, "weight": self._WEIGHTS["kdj"]}
        total += kdj_score * self._WEIGHTS["kdj"]

        boll_score = self._score_boll(s)
        detail["boll"] = {"score": boll_score, "weight": self._WEIGHTS["boll"]}
        total += boll_score * self._WEIGHTS["boll"]

        vol_score = self._score_volume(s)
        detail["volume"] = {"score": vol_score, "weight": self._WEIGHTS["volume"]}
        total += vol_score * self._WEIGHTS["volume"]

        return clamp_score(round(total, 2)), detail

    # --- individual signals -------------------------------------------------

    def _score_ma(self, s: IndicatorSnapshot) -> float:
        """Bullish when MA5 > MA10 > MA20 > MA60 (multi-timeframe alignment)."""
        if any(v is None for v in [s.ma5, s.ma10, s.ma20, s.ma60]):
            return 50.0
        bullish = s.ma5 > s.ma10 > s.ma20 > s.ma60  # type: ignore[operator]
        bearish = s.ma5 < s.ma10 < s.ma20 < s.ma60  # type: ignore[operator]

        if bullish:
            return 90.0
        if bearish:
            return 10.0

        # Partial alignment: count how many are aligned
        long_above = (
            (1 if s.ma5 > s.ma60 else 0) +  # type: ignore[operator]
            (1 if s.ma10 > s.ma60 else 0) +  # type: ignore[operator]
            (1 if s.ma20 > s.ma60 else 0)
        )
        if long_above == 3:
            return 70.0
        if long_above == 2:
            return 50.0
        if long_above == 1:
            return 35.0
        return 25.0

    def _score_macd(self, s: IndicatorSnapshot) -> float:
        """Bullish when DIF > DEA and histogram is positive & widening."""
        if any(v is None for v in [s.macd_dif, s.macd_dea, s.macd_hist]):
            return 50.0
        score = 50.0
        if s.macd_dif > 0:
            score += 10
        else:
            score -= 10
        if s.macd_dif > s.macd_dea:
            score += 15
        else:
            score -= 15
        if s.macd_hist > 0:
            score += 10
        else:
            score -= 10
        # Histogram widening (compare trend — just use sign)
        if s.macd_dif > s.macd_dea and s.macd_dif > 0:
            score += 5
        return clamp_score(score)

    def _score_rsi(self, s: IndicatorSnapshot) -> float:
        """30-70 range rising from 30-40 is bullish. >80 overbought, <20 oversold-weak."""
        if s.rsi is None:
            return 50.0
        rsi = s.rsi
        if 40 <= rsi <= 70:
            return 75.0
        if 30 <= rsi < 40:
            return 60.0
        if rsi > 85:
            return 20.0
        if rsi > 70:
            return 40.0
        if rsi < 20:
            return 25.0
        if rsi < 30:
            return 35.0
        return 50.0

    def _score_kdj(self, s: IndicatorSnapshot) -> float:
        """Bullish: J > K > D and J < 80. Bearish: J < K < D or J > 100."""
        if any(v is None for v in [s.kdj_k, s.kdj_d, s.kdj_j]):
            return 50.0
        score = 50.0
        if s.kdj_j > s.kdj_k > s.kdj_d:  # type: ignore[operator]
            score += 20
        elif s.kdj_j < s.kdj_k < s.kdj_d:  # type: ignore[operator]
            score -= 20
        if s.kdj_j > 100:
            score -= 15
        if s.kdj_j < 20:
            score += 10  # oversold bounce potential
        if s.kdj_j > 80:
            score -= 5
        return clamp_score(score)

    def _score_boll(self, s: IndicatorSnapshot) -> float:
        """Price near middle band + rising = bullish. Near upper = overbought. Near lower = weak."""
        if any(v is None for v in [s.bb_upper, s.bb_middle, s.bb_lower, s.latest_price]):
            return 50.0
        p = s.latest_price
        upper, middle, lower = s.bb_upper, s.bb_middle, s.bb_lower  # type: ignore[assignment]
        if middle == lower:
            return 50.0
        position = (p - lower) / (upper - lower)  # 0 = lower, 1 = upper
        if 0.35 <= position <= 0.65:
            if p > middle:
                return 80.0
            return 55.0
        if position > 0.9:
            return 20.0
        if position < 0.1:
            return 15.0
        if position > 0.65:
            return 45.0
        return 40.0

    def _score_volume(self, s: IndicatorSnapshot) -> float:
        """Price up + volume expanding = bullish. Price up + volume declining = bearish divergence."""
        if any(v is None for v in [s.latest_volume, s.volume_ma20]):
            return 50.0
        vol = s.latest_volume
        vma20 = s.volume_ma20  # type: ignore[assignment]
        if vma20 == 0:
            return 50.0
        ratio = vol / vma20
        if ratio > 1.5:
            return 80.0
        if ratio > 1.2:
            return 65.0
        if ratio > 0.8:
            return 50.0
        if ratio > 0.5:
            return 35.0
        return 25.0

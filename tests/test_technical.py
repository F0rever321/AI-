from src.indicators.technical import compute_all_indicators, extract_snapshot


class TestTechnicalIndicators:
    def test_compute_returns_all_columns(self, sample_kline):
        df = compute_all_indicators(sample_kline)
        expected = [
            "ma5", "ma10", "ma20", "ma60",
            "macd_dif", "macd_dea", "macd_hist",
            "rsi", "kdj_k", "kdj_d", "kdj_j",
            "bb_upper", "bb_middle", "bb_lower",
            "volume_ma5", "volume_ma20",
        ]
        for col in expected:
            assert col in df.columns, f"Missing column: {col}"

    def test_rsi_range(self, sample_kline):
        df = compute_all_indicators(sample_kline)
        rsi = df["rsi"].dropna()
        assert (rsi >= 0).all()
        assert (rsi <= 100).all()

    def test_extract_snapshot(self, sample_kline):
        df = compute_all_indicators(sample_kline)
        snap = extract_snapshot(df)
        assert "latest_price" in snap
        assert snap["latest_price"] is not None
        assert snap["rsi"] is not None

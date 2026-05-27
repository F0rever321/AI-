import pandas as pd

from src.data.schemas import FinancialIndicators
from src.indicators.fundamental import extract_financials


class TestFundamentalIndicators:
    def test_empty_df_returns_defaults(self):
        result = extract_financials("000001", pd.DataFrame())
        assert result.symbol == "000001"
        assert result.pe_ttm is None
        assert result.roe is None

    def test_detects_known_columns(self):
        df = pd.DataFrame([{
            "净资产收益率(%)": 18.2,
            "主营业务收入增长率(%)": 25.0,
            "净利润增长率(%)": 30.0,
            "资产负债率(%)": 45.0,
        }])
        result = extract_financials("000001", df)
        assert result.pe_ttm is None  # PE comes from spot data, not financials
        assert result.roe == 18.2
        assert result.revenue_yoy == 25.0
        assert result.profit_yoy == 30.0
        assert result.debt_ratio == 45.0

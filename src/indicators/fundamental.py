import pandas as pd

from src.data.schemas import FinancialIndicators


def extract_financials(symbol: str, df: pd.DataFrame) -> FinancialIndicators:
    """
    Extract key financial metrics from AkShare's financial analysis DataFrame.
    Uses the latest available period.
    """
    result = FinancialIndicators(symbol=symbol)

    if df is None or df.empty:
        return result

    latest = df.iloc[-1]

    def _v(*keys) -> float | None:
        for k in keys:
            if k in df.columns:
                val = latest[k]
                if pd.notna(val):
                    try:
                        return round(float(val), 4)
                    except (ValueError, TypeError):
                        pass
        return None

    # PE/PB come from stock info (eastmoney), not financial statements
    result.roe = _v("净资产收益率(%)", "roe")
    result.revenue_yoy = _v("主营业务收入增长率(%)", "营业收入同比增长率", "营业总收入同比增长", "revenue_growth")
    result.profit_yoy = _v("净利润增长率(%)", "净利润同比增长率", "净利润同比增长", "profit_growth")
    result.debt_ratio = _v("资产负债率(%)", "资产负债率", "debt_ratio")

    return result


def describe_financial(f: FinancialIndicators) -> dict:
    """Convert FinancialIndicators to a plain dict for use in prompts/templates."""
    return {
        "pe_ttm": f.pe_ttm,
        "pb": f.pb,
        "roe": f.roe,
        "revenue_yoy": f.revenue_yoy,
        "profit_yoy": f.profit_yoy,
        "debt_ratio": f.debt_ratio,
        "industry_pe": f.industry_pe,
    }

from dataclasses import dataclass, field
from datetime import date


@dataclass
class StockInfo:
    symbol: str
    name: str
    industry: str = ""
    market_cap: float = 0.0
    circulating_market_cap: float = 0.0
    listing_date: str = ""
    total_shares: float = 0.0
    circulating_shares: float = 0.0


@dataclass
class FinancialIndicators:
    symbol: str
    pe_ttm: float | None = None
    pb: float | None = None
    roe: float | None = None
    revenue_yoy: float | None = None
    profit_yoy: float | None = None
    debt_ratio: float | None = None
    industry_pe: float | None = None


@dataclass
class SentimentResult:
    symbol: str
    avg_sentiment: float = 0.5
    sentiment_trend: str = "stable"
    news_count: int = 0
    positive_ratio: float = 0.0
    key_themes: list[str] = field(default_factory=list)


@dataclass
class IndicatorSnapshot:
    symbol: str
    name: str
    date: date
    # Price info
    latest_price: float = 0.0
    # MA alignment
    ma5: float | None = None
    ma10: float | None = None
    ma20: float | None = None
    ma60: float | None = None
    # MACD
    macd_dif: float | None = None
    macd_dea: float | None = None
    macd_hist: float | None = None
    # RSI
    rsi: float | None = None
    # KDJ
    kdj_k: float | None = None
    kdj_d: float | None = None
    kdj_j: float | None = None
    # Bollinger
    bb_upper: float | None = None
    bb_middle: float | None = None
    bb_lower: float | None = None
    # Volume
    volume_ma5: float | None = None
    volume_ma20: float | None = None
    latest_volume: float = 0.0
    # Financial
    financial: FinancialIndicators = field(default_factory=lambda: FinancialIndicators(symbol=""))
    # Sentiment
    sentiment: SentimentResult = field(default_factory=lambda: SentimentResult(symbol=""))

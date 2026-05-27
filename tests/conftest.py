import pandas as pd
import pytest


@pytest.fixture
def sample_kline() -> pd.DataFrame:
    """Generate 200 days of synthetic OHLCV data."""
    import numpy as np

    np.random.seed(42)
    n = 200
    dates = pd.date_range(end="2025-05-22", periods=n, freq="B")
    close = 10.0 + np.cumsum(np.random.randn(n) * 0.2)
    high = close + np.abs(np.random.randn(n) * 0.3)
    low = close - np.abs(np.random.randn(n) * 0.3)
    open_ = low + np.random.rand(n) * (high - low)
    volume = np.random.randint(1_000_000, 10_000_000, n)

    return pd.DataFrame({
        "date": dates,
        "open": open_,
        "high": high,
        "low": low,
        "close": close,
        "volume": volume,
    })

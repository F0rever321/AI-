import pandas as pd


def compute_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute all technical indicators on an OHLCV DataFrame.
    Expects columns: date, open, high, low, close, volume.
    Returns the same DataFrame with additional indicator columns.
    """
    if df.empty or "close" not in df.columns:
        return df

    df = df.copy()

    # --- Moving Averages ---
    df["ma5"] = df["close"].rolling(5).mean()
    df["ma10"] = df["close"].rolling(10).mean()
    df["ma20"] = df["close"].rolling(20).mean()
    df["ma60"] = df["close"].rolling(60).mean()

    # --- EMA for MACD ---
    ema12 = df["close"].ewm(span=12, adjust=False).mean()
    ema26 = df["close"].ewm(span=26, adjust=False).mean()
    df["macd_dif"] = ema12 - ema26
    df["macd_dea"] = df["macd_dif"].ewm(span=9, adjust=False).mean()
    df["macd_hist"] = (df["macd_dif"] - df["macd_dea"]) * 2

    # --- RSI (14) ---
    delta = df["close"].diff()
    gain = delta.clip(lower=0)
    loss = (-delta).clip(lower=0)
    avg_gain = gain.ewm(alpha=1 / 14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / 14, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, 1e-10)
    df["rsi"] = 100.0 - (100.0 / (1.0 + rs))

    # --- KDJ (9, 3, 3) ---
    low_n = df["low"].rolling(9).min()
    high_n = df["high"].rolling(9).max()
    rsv = (df["close"] - low_n) / (high_n - low_n).replace(0, 1e-10) * 100
    k = rsv.ewm(alpha=1 / 3, adjust=False).mean()
    d = k.ewm(alpha=1 / 3, adjust=False).mean()
    df["kdj_k"] = k
    df["kdj_d"] = d
    df["kdj_j"] = 3 * k - 2 * d

    # --- Bollinger Bands (20, 2) ---
    df["bb_middle"] = df["close"].rolling(20).mean()
    bb_std = df["close"].rolling(20).std()
    df["bb_upper"] = df["bb_middle"] + 2 * bb_std
    df["bb_lower"] = df["bb_middle"] - 2 * bb_std

    # --- Volume MAs ---
    df["volume_ma5"] = df["volume"].rolling(5).mean()
    df["volume_ma20"] = df["volume"].rolling(20).mean()

    return df


def extract_snapshot(df: pd.DataFrame) -> dict:
    """Extract the latest indicator values from the DataFrame."""
    if df.empty:
        return {}
    row = df.iloc[-1]
    return {
        "latest_price": _f(row.get("close")),
        "ma5": _f(row.get("ma5")),
        "ma10": _f(row.get("ma10")),
        "ma20": _f(row.get("ma20")),
        "ma60": _f(row.get("ma60")),
        "macd_dif": _f(row.get("macd_dif")),
        "macd_dea": _f(row.get("macd_dea")),
        "macd_hist": _f(row.get("macd_hist")),
        "rsi": _f(row.get("rsi")),
        "kdj_k": _f(row.get("kdj_k")),
        "kdj_d": _f(row.get("kdj_d")),
        "kdj_j": _f(row.get("kdj_j")),
        "bb_upper": _f(row.get("bb_upper")),
        "bb_middle": _f(row.get("bb_middle")),
        "bb_lower": _f(row.get("bb_lower")),
        "volume_ma5": _f(row.get("volume_ma5")),
        "volume_ma20": _f(row.get("volume_ma20")),
        "latest_volume": _f(row.get("volume")),
    }


def _f(val) -> float | None:
    if pd.isna(val):
        return None
    return round(float(val), 4)

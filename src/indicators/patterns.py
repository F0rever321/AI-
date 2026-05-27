"""Candlestick pattern recognition for A-share technical analysis."""

import pandas as pd
import numpy as np


def detect_all_patterns(df: pd.DataFrame) -> list[dict]:
    """Detect common candlestick patterns in the last 20 candles.
    Returns list of {pattern_name, date, type (bullish/bearish), description}.
    """
    if df.empty or len(df) < 5:
        return []

    df = df.tail(30).copy().reset_index(drop=True)
    patterns = []

    patterns.extend(_three_white_soldiers(df))
    patterns.extend(_three_black_crows(df))
    patterns.extend(_morning_star(df))
    patterns.extend(_evening_star(df))
    patterns.extend(_hammer_hanging_man(df))
    patterns.extend(_engulfing(df))
    patterns.extend(_piercing_dark_cloud(df))
    patterns.extend(_doji(df))
    patterns.extend(_bullish_bearish_harami(df))

    # Sort by date descending, most recent first
    patterns.sort(key=lambda x: str(x.get("date", "")), reverse=True)
    return patterns[-10:]  # Return up to 10 patterns


def _body(row):
    return abs(row["close"] - row["open"])


def _upper_shadow(row):
    return row["high"] - max(row["close"], row["open"])


def _lower_shadow(row):
    return min(row["close"], row["open"]) - row["low"]


def _is_bullish(row):
    return row["close"] > row["open"]


def _is_bearish(row):
    return row["close"] < row["open"]


# ---- Individual Patterns ----


def _three_white_soldiers(df):
    """Three consecutive bullish candles with increasing closes."""
    results = []
    for i in range(2, len(df)):
        c1, c2, c3 = df.iloc[i - 2], df.iloc[i - 1], df.iloc[i]
        if (_is_bullish(c1) and _is_bullish(c2) and _is_bullish(c3)
                and c3["close"] > c2["close"] > c1["close"]
                and c3["open"] < c2["close"] and c2["open"] < c1["close"]
                and _body(c1) > 0 and _body(c2) > 0 and _body(c3) > 0):
            results.append({
                "pattern": "三个白武士 (Three White Soldiers)",
                "date": str(c3.get("date", "")),
                "type": "bullish",
                "description": "连续三日阳线，收盘价逐日走高，强烈看涨信号",
            })
    return results


def _three_black_crows(df):
    """Three consecutive bearish candles with decreasing closes."""
    results = []
    for i in range(2, len(df)):
        c1, c2, c3 = df.iloc[i - 2], df.iloc[i - 1], df.iloc[i]
        if (_is_bearish(c1) and _is_bearish(c2) and _is_bearish(c3)
                and c3["close"] < c2["close"] < c1["close"]
                and c3["open"] > c2["close"] and c2["open"] > c1["close"]
                and _body(c1) > 0 and _body(c2) > 0 and _body(c3) > 0):
            results.append({
                "pattern": "三只乌鸦 (Three Black Crows)",
                "date": str(c3.get("date", "")),
                "type": "bearish",
                "description": "连续三日阴线，收盘价逐日走低，强烈看跌信号",
            })
    return results


def _morning_star(df):
    """Morning star: bearish + small body + bullish reversal."""
    results = []
    for i in range(2, len(df)):
        c1, c2, c3 = df.iloc[i - 2], df.iloc[i - 1], df.iloc[i]
        b1, b2, b3 = _body(c1), _body(c2), _body(c3)
        if b1 == 0 or b2 == 0 or b3 == 0:
            continue
        if (_is_bearish(c1) and _is_bullish(c3)
                and b2 < b1 * 0.4 and b2 < b3 * 0.3
                and c3["close"] > (c1["open"] + c1["close"]) / 2
                and c2["low"] < min(c1["close"], c3["open"])):
            results.append({
                "pattern": "早晨之星 (Morning Star)",
                "date": str(c3.get("date", "")),
                "type": "bullish",
                "description": "下跌后出现小实体星线+跳空阳线，趋势反转看涨",
            })
    return results


def _evening_star(df):
    """Evening star: bullish + small body + bearish reversal."""
    results = []
    for i in range(2, len(df)):
        c1, c2, c3 = df.iloc[i - 2], df.iloc[i - 1], df.iloc[i]
        b1, b2, b3 = _body(c1), _body(c2), _body(c3)
        if b1 == 0 or b2 == 0 or b3 == 0:
            continue
        if (_is_bullish(c1) and _is_bearish(c3)
                and b2 < b1 * 0.4 and b2 < b3 * 0.3
                and c3["close"] < (c1["open"] + c1["close"]) / 2
                and c2["high"] > max(c1["close"], c3["open"])):
            results.append({
                "pattern": "黄昏之星 (Evening Star)",
                "date": str(c3.get("date", "")),
                "type": "bearish",
                "description": "上涨后出现小实体星线+跳空阴线，趋势反转看跌",
            })
    return results


def _hammer_hanging_man(df):
    """Hammer (bullish) and hanging man (bearish) patterns."""
    results = []
    for i in range(len(df)):
        c = df.iloc[i]
        body = _body(c)
        lower = _lower_shadow(c)
        upper = _upper_shadow(c)
        if body == 0 or c["high"] == c["low"]:
            continue
        total_range = c["high"] - c["low"]
        if total_range == 0:
            continue
        # Small body at top, long lower shadow
        if (lower > body * 2 and upper < body * 0.6
                and body < total_range * 0.35):
            # Check context for hammer vs hanging man
            if i >= 3:
                prev_trend = df["close"].iloc[i - 3:i].mean()
                if c["close"] < prev_trend:
                    results.append({
                        "pattern": "锤子线 (Hammer)",
                        "date": str(c.get("date", "")),
                        "type": "bullish",
                        "description": "下跌趋势中出现长下影线+小实体，底部反转看涨",
                    })
                elif c["close"] > prev_trend:
                    results.append({
                        "pattern": "上吊线 (Hanging Man)",
                        "date": str(c.get("date", "")),
                        "type": "bearish",
                        "description": "上涨趋势中出现长下影线+小实体，顶部反转看跌",
                    })
    return results


def _engulfing(df):
    """Bullish/bearish engulfing patterns."""
    results = []
    for i in range(1, len(df)):
        c1, c2 = df.iloc[i - 1], df.iloc[i]
        b1, b2 = _body(c1), _body(c2)
        if b1 == 0 or b2 == 0:
            continue
        # Bullish engulfing
        if (_is_bearish(c1) and _is_bullish(c2)
                and c2["open"] < c1["close"] and c2["close"] > c1["open"]
                and b2 > b1 * 1.1):
            results.append({
                "pattern": "看涨吞没 (Bullish Engulfing)",
                "date": str(c2.get("date", "")),
                "type": "bullish",
                "description": "阴线被更大阳线完全吞没，强烈反转看涨",
            })
        # Bearish engulfing
        if (_is_bullish(c1) and _is_bearish(c2)
                and c2["open"] > c1["close"] and c2["close"] < c1["open"]
                and b2 > b1 * 1.1):
            results.append({
                "pattern": "看跌吞没 (Bearish Engulfing)",
                "date": str(c2.get("date", "")),
                "type": "bearish",
                "description": "阳线被更大阴线完全吞没，强烈反转看跌",
            })
    return results


def _piercing_dark_cloud(df):
    """Piercing line (bullish) and dark cloud cover (bearish)."""
    results = []
    for i in range(1, len(df)):
        c1, c2 = df.iloc[i - 1], df.iloc[i]
        b1, b2 = _body(c1), _body(c2)
        if b1 == 0 or b2 == 0:
            continue
        mid1 = (c1["open"] + c1["close"]) / 2
        # Piercing line
        if (_is_bearish(c1) and _is_bullish(c2)
                and c2["open"] < c1["low"] and c2["close"] > mid1
                and c2["close"] < c1["open"]):
            results.append({
                "pattern": "刺透形态 (Piercing Line)",
                "date": str(c2.get("date", "")),
                "type": "bullish",
                "description": "跳空低开后大幅回升收阳过半，底部反转看涨",
            })
        # Dark cloud cover
        if (_is_bullish(c1) and _is_bearish(c2)
                and c2["open"] > c1["high"] and c2["close"] < mid1
                and c2["close"] > c1["open"]):
            results.append({
                "pattern": "乌云盖顶 (Dark Cloud Cover)",
                "date": str(c2.get("date", "")),
                "type": "bearish",
                "description": "跳空高开后大幅回落收阴过半，顶部反转看跌",
            })
    return results


def _doji(df):
    """Doji patterns (十字星)."""
    results = []
    for i in range(len(df)):
        c = df.iloc[i]
        body = _body(c)
        total = c["high"] - c["low"]
        if total == 0 or body > total * 0.1:
            continue
        upper = _upper_shadow(c)
        lower = _lower_shadow(c)
        # Dragonfly doji (long lower shadow)
        if lower > upper * 2 and lower > body * 3:
            results.append({
                "pattern": "蜻蜓十字 (Dragonfly Doji)",
                "date": str(c.get("date", "")),
                "type": "bullish",
                "description": "长下影十字星，买方力量增强，可能反转看涨",
            })
        # Gravestone doji (long upper shadow)
        elif upper > lower * 2 and upper > body * 3:
            results.append({
                "pattern": "墓碑十字 (Gravestone Doji)",
                "date": str(c.get("date", "")),
                "type": "bearish",
                "description": "长上影十字星，卖方压力增大，可能反转看跌",
            })
        # Standard doji
        elif upper > body and lower > body:
            results.append({
                "pattern": "十字星 (Doji)",
                "date": str(c.get("date", "")),
                "type": "neutral",
                "description": "开盘收盘接近，多空力量均衡，变盘信号",
            })
    return results


def _bullish_bearish_harami(df):
    """Bullish/bearish harami (孕线) patterns."""
    results = []
    for i in range(1, len(df)):
        c1, c2 = df.iloc[i - 1], df.iloc[i]
        b1, b2 = _body(c1), _body(c2)
        if b1 == 0 or b2 == 0:
            continue
        # Bullish harami
        if (_is_bearish(c1) and _is_bullish(c2)
                and c2["open"] > c1["close"] and c2["close"] < c1["open"]
                and b2 < b1 * 0.6):
            results.append({
                "pattern": "看涨孕线 (Bullish Harami)",
                "date": str(c2.get("date", "")),
                "type": "bullish",
                "description": "大阴线后出现小阳线被包容，下跌动能减弱",
            })
        # Bearish harami
        if (_is_bullish(c1) and _is_bearish(c2)
                and c2["open"] < c1["close"] and c2["close"] > c1["open"]
                and b2 < b1 * 0.6):
            results.append({
                "pattern": "看跌孕线 (Bearish Harami)",
                "date": str(c2.get("date", "")),
                "type": "bearish",
                "description": "大阳线后出现小阴线被包容，上涨动能减弱",
            })
    return results

from datetime import datetime, timedelta

import pandas as pd

from config.settings import settings
from src.data.cache import get_cached, set_cache

# AkShare import guard — fails with a clear message if not installed
try:
    import akshare as ak
except ImportError:
    ak = None  # type: ignore


def _check_akshare():
    if ak is None:
        raise ImportError(
            "akshare is required. Install with: pip install akshare>=1.14.0"
        )


def _format_symbol(symbol: str) -> str:
    """Normalize symbol to 6-digit string."""
    return symbol.strip().zfill(6)


def _to_sina_symbol(symbol: str) -> str:
    """Convert 6-digit code to Sina format: sz000001 or sh600519."""
    sym = _format_symbol(symbol)
    if sym.startswith(("6", "9")):
        return f"sh{sym}"
    return f"sz{sym}"


# ---------------------------------------------------------------------------
# Daily K-line
# ---------------------------------------------------------------------------


def fetch_daily_kline(
    symbol: str, start_date: str | None = None, end_date: str | None = None
) -> pd.DataFrame:
    """
    Returns OHLCV DataFrame with columns:
    date, open, high, low, close, volume, amount, pct_change, turnover
    Uses qianfuguan (forward-adjusted) pricing via Sina source.
    """
    _check_akshare()
    sym = _format_symbol(symbol)
    sina_sym = _to_sina_symbol(symbol)

    if start_date is None:
        start_date = (datetime.now() - timedelta(days=settings.technical_lookback_days + 30)).strftime("%Y%m%d")
    if end_date is None:
        end_date = datetime.now().strftime("%Y%m%d")

    cache_key = f"kline_{start_date}_{end_date}"
    cached = get_cached(sym, cache_key)
    if cached is not None:
        return cached

    df = ak.stock_zh_a_daily(
        symbol=sina_sym, start_date=start_date, end_date=end_date, adjust="qfq"
    )
    if df is None or df.empty:
        return pd.DataFrame()

    # Normalize columns to English lower-case
    col_map = {
        "date": "date", "open": "open", "high": "high", "low": "low",
        "close": "close", "volume": "volume", "amount": "amount",
        "outstanding_share": "outstanding_share", "turnover": "turnover",
    }
    df = df.rename(columns=col_map)
    for col in ["open", "high", "low", "close", "volume", "amount", "turnover"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")

    set_cache(sym, cache_key, df)
    return df


# ---------------------------------------------------------------------------
# Stock basic info
# ---------------------------------------------------------------------------


def fetch_stock_info(symbol: str) -> dict:
    """
    Returns stock basic info dict with keys:
    name, industry, market_cap, circulating_market_cap, listing_date
    Uses eastmoney first, falls back to Sina page scraping.
    """
    _check_akshare()
    sym = _format_symbol(symbol)

    cached = get_cached(sym, "info")
    if cached is not None:
        row = cached.iloc[0].to_dict()
        # Only use cache if it has real data (not default fallback)
        if row.get("name") != f"股票{sym}":
            return row

    info = {"name": f"股票{sym}", "industry": "", "market_cap": 0.0,
            "circulating_market_cap": 0.0, "listing_date": ""}

    # Try eastmoney
    try:
        df = ak.stock_individual_info_em(symbol=sym)
        if df is not None and not df.empty:
            for _, row in df.iterrows():
                key = str(row.iloc[0]).strip()
                val = row.iloc[1]
                if key == "股票简称":
                    info["name"] = str(val)
                elif key == "行业":
                    info["industry"] = str(val) if val is not None else ""
                elif key == "总市值":
                    info["market_cap"] = _parse_float(val)
                elif key == "流通市值":
                    info["circulating_market_cap"] = _parse_float(val)
                elif key == "上市时间":
                    info["listing_date"] = str(val) if val is not None else ""
    except Exception:
        pass

    # Fallback: scrape Sina for stock name
    if info["name"] == f"股票{sym}":
        try:
            import re
            import requests as req
            prefix = "sh" if sym.startswith(("6", "9")) else "sz"
            url = f"https://finance.sina.com.cn/realstock/company/{prefix}{sym}/nc.shtml"
            r = req.get(url, timeout=10)
            if r.status_code == 200:
                m = re.search(r'<title>([^(]+)\((\d{6})\)', r.text)
                if m:
                    info["name"] = m.group(1).strip()
        except Exception:
            pass

    # Only cache if we got real data
    if info["name"] != f"股票{sym}":
        result_df = pd.DataFrame([info])
        set_cache(sym, "info", result_df)
    return info


def fetch_stock_spot(symbol: str) -> dict:
    """Fetch real-time spot data including PE/PB from eastmoney."""
    _check_akshare()
    sym = _format_symbol(symbol)
    cached = get_cached(sym, "spot")
    if cached is not None and not cached.empty:
        row = cached.iloc[0]
        return {"pe": row.get("pe", None), "pb": row.get("pb", None)}

    try:
        import requests
        secid = f"0.{sym}" if sym.startswith(("0", "3")) else f"1.{sym}"
        url = "https://push2.eastmoney.com/api/qt/stock/get"
        params = {"secid": secid, "fields": "f43,f57,f58,f100,f162,f167"}
        r = requests.get(url, params=params, timeout=10)
        if r.status_code == 200:
            data = r.json()
            d = data.get("data", {})
            spot = {
                "pe": d.get("f162", None),
                "pb": d.get("f167", None),
                "price": d.get("f43", None),
            }
            # Clean: eastmoney returns "/" for unavailable values
            for k in ["pe", "pb", "price"]:
                if spot[k] == "/" or spot[k] == "-":
                    spot[k] = None
                elif spot[k] is not None:
                    try:
                        spot[k] = float(spot[k])
                    except (ValueError, TypeError):
                        spot[k] = None
            result_df = pd.DataFrame([spot])
            set_cache(sym, "spot", result_df)
            return spot
    except Exception:
        pass
    return {"pe": None, "pb": None}


# ---------------------------------------------------------------------------
# Financial indicators
# ---------------------------------------------------------------------------


def fetch_financial_indicators(symbol: str) -> pd.DataFrame:
    """Returns financial indicator DataFrame from AkShare."""
    _check_akshare()
    sym = _format_symbol(symbol)

    cached = get_cached(sym, "financials")
    if cached is not None:
        return cached

    try:
        df = ak.stock_financial_analysis_indicator(symbol=sym, start_year="2020")
        if df is not None and not df.empty:
            set_cache(sym, "financials", df)
            return df
    except Exception:
        pass
    return pd.DataFrame()


# ---------------------------------------------------------------------------
# News
# ---------------------------------------------------------------------------


def fetch_news(symbol: str, limit: int = 20) -> pd.DataFrame:
    """Returns recent news for the stock. Uses Caixin market news + keyword
    filtering as primary source (reliable), eastmoney as secondary."""
    _check_akshare()
    sym = _format_symbol(symbol)

    cached = get_cached(sym, "news")
    if cached is not None:
        return cached.head(limit)

    # Try eastmoney (stock-specific, may fail)
    try:
        df = ak.stock_info_global_em(symbol=sym)
        if df is not None and not df.empty:
            if "title" not in df.columns and df.shape[1] >= 2:
                df = df.rename(columns={df.columns[0]: "time", df.columns[1]: "title"})
            if "time" in df.columns:
                df["time"] = pd.to_datetime(df["time"], errors="coerce")
            set_cache(sym, "news", df)
            return df.head(limit)
    except Exception:
        pass

    # Primary: Caixin market news (100 articles/day) with keyword filtering
    try:
        info = fetch_stock_info(sym)
        name = info.get("name", "")
        df = ak.stock_news_main_cx()
        if df is not None and not df.empty:
            # Caixin columns: tag, summary, url
            title_col = "summary" if "summary" in df.columns else df.columns[1]
            # Build keywords: stock code, name, and industry-related terms
            keywords = [sym, sym.lstrip("0")]
            if name and name != f"股票{sym}":
                # Also add individual characters from short names (e.g. "茅台" -> 茅,台)
                short_name = name.replace(" ", "")
                if len(short_name) <= 4:
                    keywords.append(short_name)
                # Add the first 2 chars as a phrase
                if len(short_name) >= 2:
                    keywords.append(short_name[:2])
            # Filter
            pattern = "|".join(keywords)
            mask = df[title_col].str.contains(pattern, na=False, case=False)
            df = df[mask]
            if not df.empty:
                df = df.rename(columns={title_col: "title"})
                if "tag" in df.columns:
                    df["time"] = df["tag"]  # tag contains category + implied recency
                set_cache(sym, "news", df)
                return df.head(limit)
            # If no match, return top general news as market context
            df_all = ak.stock_news_main_cx()
            if df_all is not None and not df_all.empty:
                df_all = df_all.rename(columns={df_all.columns[1]: "title"})
                return df_all.head(limit)
    except Exception:
        pass

    # Fallback: Sina news
    try:
        info = fetch_stock_info(sym) if info is None else info
        name = info.get("name", "")
        df = ak.stock_info_global_sina()
        if df is not None and not df.empty:
            title_col = df.columns[1] if len(df.columns) > 1 else df.columns[0]
            keywords = [sym, sym.lstrip("0")]
            if name and name != f"股票{sym}":
                if len(name) <= 4:
                    keywords.append(name)
                if len(name) >= 2:
                    keywords.append(name[:2])
            pattern = "|".join(keywords)
            mask = df[title_col].str.contains(pattern, na=False, case=False)
            df = df[mask]
            if not df.empty:
                df = df.rename(columns={title_col: "title", df.columns[0]: "time"})
                set_cache(sym, "news", df)
                return df.head(limit)
    except Exception:
        pass
    return pd.DataFrame()


def fetch_intraday(symbol: str) -> pd.DataFrame:
    """Returns 5-minute intraday data for recent ~2 months (Sina source)."""
    _check_akshare()
    sym = _format_symbol(symbol)
    sina_sym = _to_sina_symbol(symbol)

    cached = get_cached(sym, "intraday")
    if cached is not None:
        return cached

    try:
        df = ak.stock_zh_a_minute(symbol=sina_sym, period="5")
        if df is not None and not df.empty:
            if "day" in df.columns:
                df["day"] = pd.to_datetime(df["day"], errors="coerce")
            for col in ["open", "high", "low", "close", "volume"]:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors="coerce")
            set_cache(sym, "intraday", df)
            return df
    except Exception:
        pass
    return pd.DataFrame()


# ---------------------------------------------------------------------------
# Industry PE (best-effort)
# ---------------------------------------------------------------------------


def fetch_industry_pe(symbol: str) -> float | None:
    """Attempt to get industry average PE for relative valuation context."""
    _check_akshare()
    try:
        info = fetch_stock_info(symbol)
        industry = info.get("industry", "")
        if not industry:
            return None

        cached = get_cached(industry.replace("/", "_"), "industry_pe")
        if cached is not None and "pe" in cached.columns:
            val = cached["pe"].iloc[0]
            return float(val) if pd.notna(val) else None

        # AkShare doesn't have a direct industry PE endpoint;
        # use the stock's own financial indicators as fallback
        # and mark industry_pe as unavailable for now.
        return None
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _parse_float(val) -> float:
    """Parse a value that may be a string like '1.23亿' or '4567万' to float (元)."""
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        pass
    multipliers = {"亿": 1e8, "万": 1e4, "万亿": 1e12}
    for unit, mult in multipliers.items():
        if s.endswith(unit):
            try:
                return float(s[:-len(unit)]) * mult
            except ValueError:
                pass
    return 0.0

import json
import os
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from config.settings import settings

CACHE_DIR = Path(__file__).parent.parent.parent / ".cache"


def _cache_path(symbol: str, key: str) -> Path:
    return CACHE_DIR / f"{symbol}_{key}.parquet"


def _meta_path(symbol: str, key: str) -> Path:
    return CACHE_DIR / f"{symbol}_{key}.meta.json"


def get_cached(symbol: str, key: str) -> pd.DataFrame | None:
    cache_file = _cache_path(symbol, key)
    meta_file = _meta_path(symbol, key)
    if not cache_file.exists() or not meta_file.exists():
        return None
    try:
        meta = json.loads(meta_file.read_text(encoding="utf-8"))
        cached_at = datetime.fromisoformat(meta["cached_at"])
        ttl = timedelta(hours=settings.cache_ttl_hours)
        if datetime.now() - cached_at > ttl:
            return None
        return pd.read_parquet(cache_file)
    except Exception:
        return None


def set_cache(symbol: str, key: str, df: pd.DataFrame) -> None:
    os.makedirs(CACHE_DIR, exist_ok=True)
    cache_file = _cache_path(symbol, key)
    meta_file = _meta_path(symbol, key)
    df.to_parquet(cache_file, index=False)
    meta = {"cached_at": datetime.now().isoformat(), "rows": len(df)}
    meta_file.write_text(json.dumps(meta), encoding="utf-8")

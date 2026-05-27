from datetime import date, datetime

from config.settings import settings
from src.data.fetcher import (
    fetch_daily_kline,
    fetch_financial_indicators,
    fetch_industry_pe,
    fetch_news,
    fetch_stock_info,
    fetch_stock_spot,
)
from src.data.schemas import IndicatorSnapshot
from src.indicators.fundamental import extract_financials
from src.indicators.sentiment import analyze_news_sentiment
from src.indicators.technical import compute_all_indicators, extract_snapshot
from src.report.model import DiagnosisReport
from src.report.renderer import render_console, render_json, render_markdown
from src.scoring.aggregator import ScoreAggregator


def run_diagnosis(symbol: str) -> tuple[DiagnosisReport, IndicatorSnapshot, dict]:
    """Full pipeline: fetch → calculate → score → AI → report."""
    sym = symbol.strip().zfill(6)

    # 1. Fetch data ---------------------------------------------------------
    info = fetch_stock_info(sym)
    kline = fetch_daily_kline(sym)
    fin_df = fetch_financial_indicators(sym)
    news_df = fetch_news(sym)
    industry_pe = fetch_industry_pe(sym)

    # 2. Calculate indicators ------------------------------------------------
    kline = compute_all_indicators(kline)
    tech_snap = extract_snapshot(kline)
    financials = extract_financials(sym, fin_df)
    financials.industry_pe = industry_pe

    # Inject PE/PB from spot data
    spot = fetch_stock_spot(sym)
    if spot.get("pe") is not None:
        financials.pe_ttm = spot["pe"]
    if spot.get("pb") is not None:
        financials.pb = spot["pb"]

    sentiment = analyze_news_sentiment(news_df, info.get("name", ""))

    today = date.today()

    snapshot = IndicatorSnapshot(
        symbol=sym,
        name=info.get("name", f"股票{sym}"),
        date=today,
        financial=financials,
        sentiment=sentiment,
        **tech_snap,
    )

    # 3. Rule-based scoring --------------------------------------------------
    aggregator = ScoreAggregator(
        w_tech=settings.weight_technical,
        w_fund=settings.weight_fundamental,
        w_sent=settings.weight_sentiment,
    )
    scores = aggregator.score(snapshot)
    # Inject industry/market_cap info into scores for use by AI prompt
    scores["industry"] = info.get("industry", "")
    scores["market_cap"] = info.get("market_cap", 0)

    # 4. AI synthesis (lazy import) ------------------------------------------
    from src.ai.synthesizer import synthesize

    report = synthesize(snapshot, scores)

    return report, snapshot, scores


def output_report(
    report: DiagnosisReport,
    snapshot: IndicatorSnapshot,
    scores: dict,
    fmt: str = "console",
    output_path: str | None = None,
) -> str:
    """Render the report in the requested format."""
    if fmt == "json":
        content = render_json(report)
    elif fmt == "markdown":
        content = render_markdown(report, snapshot)
    else:
        content = render_console(report, snapshot)

    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(render_markdown(report, snapshot) if fmt == "markdown" else render_json(report))

    return content if isinstance(content, str) else ""

"""CLI entry point for the stock diagnosis tool."""

import typer

from src.pipeline import output_report, run_diagnosis

app = typer.Typer(
    name="stock-diagnosis",
    help="AI-powered A-share stock diagnosis tool",
)


@app.command()
def diagnose(
    symbol: str = typer.Argument(..., help="Stock code, e.g. 000001 or 600519"),
    output: str = typer.Option(None, "--output", "-o", help="Save report to file"),
    fmt: str = typer.Option("console", "--format", "-f", help="Output format: console, markdown, json"),
):
    """Run full AI diagnosis pipeline for a stock."""
    typer.echo(f"正在分析 {symbol.strip().zfill(6)} ...")
    report, snapshot, scores = run_diagnosis(symbol)
    output_report(report, snapshot, scores, fmt=fmt, output_path=output)


@app.command()
def score_only(
    symbol: str = typer.Argument(..., help="Stock code, e.g. 000001 or 600519"),
):
    """Run only rule-based scoring (no AI synthesis)."""
    from config.settings import settings
    from src.data.fetcher import fetch_daily_kline, fetch_financial_indicators, fetch_news, fetch_stock_info
    from src.data.schemas import IndicatorSnapshot
    from src.indicators.fundamental import extract_financials
    from src.indicators.sentiment import analyze_news_sentiment
    from src.indicators.technical import compute_all_indicators, extract_snapshot
    from src.scoring.aggregator import ScoreAggregator
    from datetime import date

    sym = symbol.strip().zfill(6)
    info = fetch_stock_info(sym)

    kline = compute_all_indicators(fetch_daily_kline(sym))
    tech_snap = extract_snapshot(kline)
    financials = extract_financials(sym, fetch_financial_indicators(sym))
    sentiment = analyze_news_sentiment(fetch_news(sym))

    snapshot = IndicatorSnapshot(
        symbol=sym,
        name=info.get("name", sym),
        date=date.today(),
        financial=financials,
        sentiment=sentiment,
        **tech_snap,
    )

    agg = ScoreAggregator(
        w_tech=settings.weight_technical,
        w_fund=settings.weight_fundamental,
        w_sent=settings.weight_sentiment,
    )
    scores = agg.score(snapshot)

    typer.echo(f"\n{snapshot.name} ({sym})")
    typer.echo(f"综合: {scores['overall_score']}/100")
    typer.echo(f"技术面: {scores['technical_score']}/100")
    typer.echo(f"基本面: {scores['fundamental_score']}/100")
    typer.echo(f"情绪面: {scores['sentiment_score']}/100")


if __name__ == "__main__":
    app()

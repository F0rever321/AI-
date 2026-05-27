import json

from config.settings import settings
from src.ai.client import get_deepseek_client
from src.ai.prompts import DIAGNOSIS_TEMPLATE, SYSTEM_PROMPT
from src.data.schemas import IndicatorSnapshot
from src.report.model import DiagnosisReport

OUTPUT_SCHEMA = """\
{
  "symbol": "string (6-digit stock code)",
  "name": "string (stock name)",
  "overall_score": int (0-100),
  "technical_score": int (0-100),
  "fundamental_score": int (0-100),
  "sentiment_score": int (0-100),
  "confidence": "HIGH" | "MEDIUM" | "LOW",
  "summary": "string (2-3 paragraphs in Chinese, comprehensive diagnosis)",
  "key_findings": [
    {"finding": "string (specific finding in Chinese)", "dimension": "technical" | "fundamental" | "sentiment" | "comprehensive"}
  ],
  "risk_warnings": [
    {"risk": "string (risk description in Chinese)", "severity": "HIGH" | "MEDIUM" | "LOW", "detail": "string"}
  ],
  "data_quality_notes": "string (notes about missing or stale data)"
}"""

DEEPSEEK_SYSTEM = SYSTEM_PROMPT + f"""

OUTPUT FORMAT: You MUST output ONLY valid JSON, no markdown fences, no extra text.
The JSON must follow this exact schema:

{OUTPUT_SCHEMA}

CRITICAL: Output pure JSON starting with {{ and ending with }}. No ```json```, no explanation."""


def synthesize(snapshot: IndicatorSnapshot, scores: dict) -> DiagnosisReport:
    """Call LLM API to produce a structured diagnosis report."""
    s = snapshot
    f = s.financial
    sent = s.sentiment

    def _fmt(v, default="N/A"):
        if v is None:
            return default
        if isinstance(v, float):
            return f"{v:.2f}"
        return str(v)

    vs_ma5 = _pct(s.latest_price, s.ma5)
    vs_ma20 = _pct(s.latest_price, s.ma20)
    vs_ma60 = _pct(s.latest_price, s.ma60)

    if s.bb_upper and s.bb_lower and s.bb_lower != s.bb_upper:
        bb_pos = round((s.latest_price - s.bb_lower) / (s.bb_upper - s.bb_lower) * 100, 1)
    else:
        bb_pos = "N/A"

    vol_ratio = round(s.latest_volume / s.volume_ma20, 2) if (s.latest_volume and s.volume_ma20 and s.volume_ma20 > 0) else "N/A"

    prompt = DIAGNOSIS_TEMPLATE.format(
        symbol=s.symbol,
        name=s.name,
        industry=scores.get("industry", "N/A"),
        market_cap=scores.get("market_cap", "N/A"),
        latest_price=_fmt(s.latest_price),
        vs_ma5=vs_ma5,
        vs_ma20=vs_ma20,
        vs_ma60=vs_ma60,
        macd_dif=_fmt(s.macd_dif),
        macd_dea=_fmt(s.macd_dea),
        macd_hist=_fmt(s.macd_hist),
        rsi=_fmt(s.rsi),
        kdj_k=_fmt(s.kdj_k),
        kdj_d=_fmt(s.kdj_d),
        kdj_j=_fmt(s.kdj_j),
        bb_position=_fmt(bb_pos),
        vol_ratio=_fmt(vol_ratio),
        technical_score=scores["technical_score"],
        fundamental_score=scores["fundamental_score"],
        sentiment_score=scores["sentiment_score"],
        pe=_fmt(f.pe_ttm),
        industry_pe=_fmt(f.industry_pe),
        pb=_fmt(f.pb),
        roe=_fmt(f.roe),
        revenue_growth=_fmt(f.revenue_yoy),
        profit_growth=_fmt(f.profit_yoy),
        debt_ratio=_fmt(f.debt_ratio),
        news_count=sent.news_count,
        avg_sentiment=_fmt(sent.avg_sentiment),
        sentiment_trend=sent.sentiment_trend,
        positive_ratio=_fmt(sent.positive_ratio),
        key_themes=", ".join(sent.key_themes) if sent.key_themes else "None",
    )

    try:
        if settings.llm_provider == "anthropic":
            report = _call_anthropic(prompt)
        else:
            report = _call_deepseek(prompt)
        return report
    except Exception as exc:
        return DiagnosisReport(
            symbol=s.symbol,
            name=s.name,
            overall_score=int(scores["overall_score"]),
            technical_score=int(scores["technical_score"]),
            fundamental_score=int(scores["fundamental_score"]),
            sentiment_score=int(scores["sentiment_score"]),
            confidence="LOW",
            summary=f"AI synthesis failed: {exc}. Using rule-based scores only.",
            key_findings=[],
            risk_warnings=[],
            data_quality_notes=f"Synthesis error: {exc}",
        )


def _call_deepseek(prompt: str) -> DiagnosisReport:
    client = get_deepseek_client()
    response = client.chat.completions.create(
        model=settings.deepseek_model,
        messages=[
            {"role": "system", "content": DEEPSEEK_SYSTEM},
            {"role": "user", "content": prompt},
        ],
        max_tokens=2048,
        temperature=0.3,
        response_format={"type": "json_object"},
    )
    raw = response.choices[0].message.content
    return DiagnosisReport.model_validate_json(raw)


def _call_anthropic(prompt: str) -> DiagnosisReport:
    from anthropic import Anthropic

    client = Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
        output_config={
            "format": {
                "type": "json_schema",
                "schema": DiagnosisReport.model_json_schema(),
            }
        },
    )
    raw = response.content[0].text
    return DiagnosisReport.model_validate_json(raw)


def _pct(current: float, reference: float | None) -> str:
    if current is None or reference is None or reference == 0:
        return "N/A"
    return f"{round((current / reference - 1) * 100, 2)}"

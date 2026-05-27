import json
from datetime import datetime

from src.data.schemas import IndicatorSnapshot
from src.report.model import DiagnosisReport

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text
    _console = Console()
    _rich_available = True
except ImportError:
    _console = None  # type: ignore
    _rich_available = False


def render_console(report: DiagnosisReport, snapshot: IndicatorSnapshot) -> str:
    """Print a rich terminal report."""
    if not _rich_available:
        lines = _render_plain(report, snapshot)
        for line in lines:
            print(line)
        return "\n".join(lines)

    c = _console

    # Header
    c.print()
    c.rule(f"[bold cyan]AI 诊股报告 — {report.name} ({report.symbol})[/bold cyan]")
    c.print(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    c.print()

    # Score summary table
    score_table = Table(title="综合评分", box=None)
    score_table.add_column("维度", style="cyan")
    score_table.add_column("分数", justify="center", style="bold")
    score_table.add_column("评级", justify="center")

    score_table.add_row("综合", str(report.overall_score), _rating(report.overall_score))
    score_table.add_row("技术面", str(report.technical_score), _rating(report.technical_score))
    score_table.add_row("基本面", str(report.fundamental_score), _rating(report.fundamental_score))
    score_table.add_row("情绪面", str(report.sentiment_score), _rating(report.sentiment_score))
    score_table.add_row("置信度", report.confidence, "")

    c.print(score_table)
    c.print()

    # Summary
    c.print(Panel(report.summary, title="综合摘要", border_style="green"))
    c.print()

    # Key findings
    if report.key_findings:
        c.print("[bold]关键发现:[/bold]")
        for f_item in report.key_findings:
            dim_color = {"technical": "blue", "fundamental": "green", "sentiment": "yellow", "comprehensive": "magenta"}
            color = dim_color.get(f_item.dimension, "white")
            c.print(f"  - [{color}]{f_item.dimension}[/{color}] {f_item.finding}")
    c.print()

    # Risks
    if report.risk_warnings:
        c.print("[bold red]风险警示:[/bold red]")
        risk_table = Table(box=None)
        risk_table.add_column("等级", style="bold")
        risk_table.add_column("风险")
        for r in report.risk_warnings:
            sev_color = "red" if r.severity == "HIGH" else "yellow" if r.severity == "MEDIUM" else "dim"
            risk_table.add_row(f"[{sev_color}]{r.severity}[/{sev_color}]", r.risk)
        c.print(risk_table)
    c.print()

    # Data quality
    if report.data_quality_notes:
        c.print(f"[dim]数据质量: {report.data_quality_notes}[/dim]")
        c.print()

    return ""


def render_markdown(report: DiagnosisReport, snapshot: IndicatorSnapshot) -> str:
    """Render the report as a Markdown string."""
    lines = []
    lines.append(f"# AI 诊股报告 — {report.name} ({report.symbol})")
    lines.append(f"\n**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("")
    lines.append("## 综合评分")
    lines.append("")
    lines.append("| 维度 | 分数 | 评级 |")
    lines.append("|------|------|------|")
    lines.append(f"| 综合 | **{report.overall_score}** | {_rating(report.overall_score)} |")
    lines.append(f"| 技术面 | {report.technical_score} | {_rating(report.technical_score)} |")
    lines.append(f"| 基本面 | {report.fundamental_score} | {_rating(report.fundamental_score)} |")
    lines.append(f"| 情绪面 | {report.sentiment_score} | {_rating(report.sentiment_score)} |")
    lines.append(f"| 置信度 | {report.confidence} | |")
    lines.append("")
    lines.append("## 综合摘要")
    lines.append("")
    lines.append(report.summary)
    lines.append("")

    if report.key_findings:
        lines.append("## 关键发现")
        lines.append("")
        for f_item in report.key_findings:
            lines.append(f"- **[{f_item.dimension}]** {f_item.finding}")
        lines.append("")

    if report.risk_warnings:
        lines.append("## 风险警示")
        lines.append("")
        for r in report.risk_warnings:
            lines.append(f"- **{r.severity}** — {r.risk}")
        lines.append("")

    if report.data_quality_notes:
        lines.append(f"> 数据质量: {report.data_quality_notes}")
        lines.append("")

    return "\n".join(lines)


def render_json(report: DiagnosisReport) -> str:
    """Render the report as a JSON string."""
    return json.dumps(report.model_dump(), ensure_ascii=False, indent=2)


def _rating(score: int) -> str:
    if score >= 80:
        return "优秀"
    if score >= 60:
        return "良好"
    if score >= 40:
        return "一般"
    if score >= 20:
        return "较差"
    return "差"


def _render_plain(report: DiagnosisReport, snapshot: IndicatorSnapshot) -> list[str]:
    """Plain-text fallback when Rich is not available."""
    lines = []
    lines.append(f"=== AI诊股报告 — {report.name} ({report.symbol}) ===")
    lines.append(f"综合: {report.overall_score}/100 ({_rating(report.overall_score)})")
    lines.append(f"技术面: {report.technical_score} | 基本面: {report.fundamental_score} | 情绪面: {report.sentiment_score}")
    lines.append(f"置信度: {report.confidence}")
    lines.append(f"\n摘要: {report.summary}")
    if report.risk_warnings:
        lines.append("\n风险:")
        for r in report.risk_warnings:
            lines.append(f"  [{r.severity}] {r.risk}")
    return lines

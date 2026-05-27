"""Streamlit web dashboard for AI stock diagnosis."""

import sys
from pathlib import Path
_project_root = Path(__file__).resolve().parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

from datetime import date, datetime
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.data.fetcher import *
from src.indicators.technical import compute_all_indicators, extract_snapshot
from src.indicators.fundamental import extract_financials
from src.indicators.sentiment import analyze_news_sentiment
from src.indicators.patterns import detect_all_patterns
from src.data.schemas import IndicatorSnapshot
from src.scoring.aggregator import ScoreAggregator
from config.settings import settings

st.set_page_config(page_title="AI诊股模型", page_icon="📊", layout="wide", initial_sidebar_state="expanded")

# ---- Dark Theme ----
st.markdown("""
<style>
    .stApp { background: linear-gradient(160deg, #0a0e17 0%, #101827 30%, #131c2e 60%, #0a1628 100%); }
    h1, h2, h3 { color: #e0e4ec !important; }
    .stMetric { background: rgba(255,255,255,0.04); border-radius: 12px; padding: 12px 8px;
        border: 1px solid rgba(255,255,255,0.06); }
    .stMetric:hover { border-color: rgba(233,69,96,0.3); }
    .stButton>button { background: linear-gradient(135deg, #e94560, #c23152); color: white;
        border: none; border-radius: 8px; font-weight: 600; padding: 10px 24px; }
    .stButton>button:hover { background: linear-gradient(135deg, #f05a72, #d63e5e); }
    section[data-testid="stSidebar"] { background: rgba(8,12,20,0.6);
        border-right: 1px solid rgba(255,255,255,0.06); }
    .stProgress > div > div { background: linear-gradient(90deg, #e94560, #f05a72); }
    .st-cb { border-color: rgba(255,255,255,0.08); }
</style>
""", unsafe_allow_html=True)


def _rating_color(score):
    if score >= 70: return "#22c55e"
    if score >= 50: return "#fbbf24"
    if score >= 30: return "#f97316"
    return "#e94560"


def _render_md(report, snapshot):
    lines = [f"# AI 诊股报告 — {report.name} ({report.symbol})", "",
             "| 维度 | 分数 |", "|------|------|",
             f"| 综合 | **{report.overall_score}** |",
             f"| 技术面 | {report.technical_score} |",
             f"| 基本面 | {report.fundamental_score} |",
             f"| 情绪面 | {report.sentiment_score} |",
             "", f"置信度: {report.confidence}", "",
             "## 综合摘要", "", report.summary, ""]
    if report.key_findings:
        lines += ["## 关键发现", ""]
        for f in report.key_findings:
            lines.append(f"- **[{f.dimension}]** {f.finding}")
        lines.append("")
    if report.risk_warnings:
        lines += ["## 风险警示", ""]
        for r in report.risk_warnings:
            lines.append(f"- **{r.severity}** — {r.risk}")
        lines.append("")
    return "\n".join(lines)


def _make_kline_chart(df, name):
    df = df.tail(120).copy()
    if "date" not in df.columns or df.empty:
        return go.Figure()
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.03, row_heights=[0.7, 0.3])
    fig.add_trace(go.Candlestick(x=df["date"], open=df["open"], high=df["high"], low=df["low"],
                  close=df["close"], name="K线", increasing_line_color="#e94560",
                  decreasing_line_color="#22c55e"), row=1, col=1)
    for ma, color, label in [("ma5", "#fbbf24", "MA5"), ("ma20", "#60a5fa", "MA20"), ("ma60", "#a78bfa", "MA60")]:
        if ma in df.columns:
            fig.add_trace(go.Scatter(x=df["date"], y=df[ma], mode="lines",
                          name=label, line=dict(width=1.2, color=color)), row=1, col=1)
    vol_colors = ["#e94560" if df["close"].iloc[i] < df["open"].iloc[i] else "#22c55e" for i in range(len(df))]
    fig.add_trace(go.Bar(x=df["date"], y=df["volume"], name="成交量",
                   marker_color=vol_colors, opacity=0.5), row=2, col=1)
    fig.update_layout(title=dict(text=f"{name} 日K线图", font=dict(color="#c0c8d4")),
                      template="plotly_dark", height=480, margin=dict(l=0, r=0, t=40, b=0),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(255,255,255,0.02)",
                      xaxis_rangeslider_visible=False,
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))
    fig.update_xaxes(gridcolor="rgba(255,255,255,0.04)")
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.04)")
    return fig


def _make_intraday_chart(df, name):
    """5-min intraday chart for the latest trading day."""
    if df.empty or "day" not in df.columns:
        return None
    latest_date = df["day"].dt.date.max()
    today_df = df[df["day"].dt.date == latest_date].copy()
    if today_df.empty:
        return None
    close_prev = df[df["day"].dt.date < latest_date]["close"].iloc[-1] if len(df[df["day"].dt.date < latest_date]) > 0 else today_df["close"].iloc[0]
    change_pct = (today_df["close"].iloc[-1] / close_prev - 1) * 100

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=today_df["day"], y=today_df["close"], mode="lines",
                  name="价格", line=dict(color="#e94560", width=1.5),
                  fill="tozeroy", fillcolor="rgba(233,69,96,0.08)"))
    fig.add_hline(y=close_prev, line_dash="dash", line_color="rgba(255,255,255,0.2)",
                  annotation_text=f"昨收 {close_prev:.2f}")
    fig.update_layout(
        title=dict(text=f"{name} 分时走势 ({latest_date})  {change_pct:+.2f}%",
                   font=dict(color="#c0c8d4")),
        template="plotly_dark", height=300, margin=dict(l=0, r=0, t=40, b=0),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(255,255,255,0.02)",
        xaxis=dict(gridcolor="rgba(255,255,255,0.04)", tickformat="%H:%M"),
        yaxis=dict(gridcolor="rgba(255,255,255,0.04)"),
    )
    return fig


def _calc_pe_pb(fin_df, price):
    result = {"pe": None, "pb": None}
    if fin_df is None or fin_df.empty or price is None:
        return result
    latest = fin_df.iloc[-1]
    for col in ["摊薄每股收益(元)", "加权每股收益(元)"]:
        if col in fin_df.columns and pd.notna(latest[col]) and float(latest[col]) > 0:
            result["pe"] = round(price / float(latest[col]), 2)
            break
    for col in ["每股净资产_调整前(元)", "每股净资产_调整后(元)"]:
        if col in fin_df.columns and pd.notna(latest[col]) and float(latest[col]) > 0:
            result["pb"] = round(price / float(latest[col]), 2)
            break
    return result


# ---- Welcome Page ----
def show_welcome():
    st.markdown("""
    <div style="text-align:center; padding: 30px 0 10px 0;">
        <h1 style="font-size:2.8rem; margin-bottom:0;">📊 AI 诊股模型</h1>
        <p style="color:#8899aa; font-size:1.1rem;">技术面 · 基本面 · 情绪面 — 三维度 A 股综合诊断</p>
    </div>
    """, unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("""<div style="background:rgba(233,69,96,0.08); border:1px solid rgba(233,69,96,0.2);
        border-radius:12px; padding:20px;"><h3 style="color:#e94560;">📈 技术面</h3>
        <p style="color:#a0aec0; font-size:0.95rem;">MA多空排列 · MACD · RSI · KDJ<br>布林带 · 量价配合 · K线形态识别<br><b>6项信号 + 10种K线形态</b></p></div>""", unsafe_allow_html=True)
    with c2:
        st.markdown("""<div style="background:rgba(96,165,250,0.08); border:1px solid rgba(96,165,250,0.2);
        border-radius:12px; padding:20px;"><h3 style="color:#60a5fa;">💰 基本面</h3>
        <p style="color:#a0aec0; font-size:0.95rem;">PE/PB 估值 · ROE 盈利能力<br>营收/利润增长率 · 资产负债率<br><b>从财报自动计算PE/PB</b></p></div>""", unsafe_allow_html=True)
    with c3:
        st.markdown("""<div style="background:rgba(167,139,250,0.08); border:1px solid rgba(167,139,250,0.2);
        border-radius:12px; padding:20px;"><h3 style="color:#a78bfa;">📰 情绪面</h3>
        <p style="color:#a0aec0; font-size:0.95rem;">财新市场新闻 · 情感分析<br>情绪趋势 · 关键词提取<br><b>100条财经新闻智能过滤</b></p></div>""", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""<div style="background:rgba(255,255,255,0.02); border:1px solid rgba(255,255,255,0.06);
    border-radius:12px; padding:20px; text-align:center;">
    <p style="color:#c0c8d4; font-size:1.05rem;">👈 <b>输入6位A股代码</b>，点击<b>「开始诊股」</b>获得AI诊断报告</p>
    <p style="color:#667788; font-size:0.85rem;">数据: 新浪财经/财新 | AI: DeepSeek | 仅供参考</p></div>""", unsafe_allow_html=True)


# ---- Sidebar ----
with st.sidebar:
    st.markdown("<h3 style='color:#e0e4ec;'>⚙️ 参数设置</h3>", unsafe_allow_html=True)
    symbol = st.text_input("股票代码", placeholder="000001 / 600519...", value="", max_chars=6)
    st.divider()
    w_tech = st.slider("技术面权重", 0.0, 1.0, 0.40, 0.05)
    w_fund = st.slider("基本面权重", 0.0, 1.0, 0.35, 0.05)
    w_sent = st.slider("情绪面权重", 0.0, 1.0, 0.25, 0.05)
    st.divider()
    use_ai = st.checkbox("启用 AI 综合分析 (DeepSeek)", value=True)
    run_btn = st.button("🚀 开始诊股", type="primary", use_container_width=True)
    st.divider()
    st.markdown("""<div style="font-size:0.8rem; color:#667788;">
    <b>示例代码</b><br>000001 平安银行<br>600519 贵州茅台<br>300750 宁德时代<br>600585 海螺水泥</div>""", unsafe_allow_html=True)

# ---- Main ----
if not run_btn:
    show_welcome()
else:
    sym = symbol.strip().zfill(6)
    pb = st.progress(0, "准备中...")
    stx = st.empty()

    try:
        stx.text("获取行情..."); pb.progress(8, "行情")
        info = fetch_stock_info(sym)

        pb.progress(16, "K线+指标")
        kline = fetch_daily_kline(sym)
        kline_date = kline["date"].max() if not kline.empty else None
        kline = compute_all_indicators(kline)
        tech_snap = extract_snapshot(kline)

        pb.progress(24, "K线形态")
        patterns = detect_all_patterns(kline)

        pb.progress(32, "分时数据")
        intraday = fetch_intraday(sym)

        stx.text("获取财务数据..."); pb.progress(40, "财务")
        fin_df = fetch_financial_indicators(sym)
        financials = extract_financials(sym, fin_df)
        financials.industry_pe = fetch_industry_pe(sym)

        price = tech_snap.get("latest_price")
        calc = _calc_pe_pb(fin_df, price)
        if financials.pe_ttm is None:
            financials.pe_ttm = calc.get("pe")
        if financials.pb is None:
            financials.pb = calc.get("pb")
        try:
            spot = fetch_stock_spot(sym)
            if spot.get("pe"): financials.pe_ttm = float(spot["pe"])
            if spot.get("pb"): financials.pb = float(spot["pb"])
        except Exception:
            pass

        pb.progress(55, "新闻")
        news_df = fetch_news(sym)
        sentiment = analyze_news_sentiment(news_df, info.get("name", ""))

        snapshot = IndicatorSnapshot(
            symbol=sym, name=info.get("name", f"股票{sym}"), date=date.today(),
            financial=financials, sentiment=sentiment, **tech_snap,
        )

        pb.progress(70, "评分")
        aggregator = ScoreAggregator(w_tech=w_tech, w_fund=w_fund, w_sent=w_sent)
        scores = aggregator.score(snapshot)
        scores["industry"] = info.get("industry", "")
        scores["market_cap"] = info.get("market_cap", 0)

        if use_ai:
            pb.progress(85, "AI分析"); stx.text("DeepSeek AI 分析中...")
            from src.ai.synthesizer import synthesize
            report = synthesize(snapshot, scores)
        else:
            from src.report.model import DiagnosisReport
            report = DiagnosisReport(symbol=sym, name=snapshot.name,
                overall_score=int(scores["overall_score"]),
                technical_score=int(scores["technical_score"]),
                fundamental_score=int(scores["fundamental_score"]),
                sentiment_score=int(scores["sentiment_score"]),
                confidence="MEDIUM", summary="(跳过AI分析)",
                key_findings=[], risk_warnings=[], data_quality_notes="")

        pb.progress(100, "完成")
        pb.empty(); stx.empty()
    except Exception as e:
        pb.empty(); stx.empty()
        st.error(f"分析失败: {e}")
        with st.expander("错误详情"):
            import traceback; st.code(traceback.format_exc())
        st.stop()

    # ============ RESULTS ============
    st.subheader(f"📋 {report.name} ({report.symbol})", divider="rainbow")

    # Data freshness
    if kline_date is not None:
        kd = kline_date.date() if hasattr(kline_date, "date") else kline_date
        lag = (date.today() - kd).days if hasattr(kd, "days") else 0
        if lag <= 1:
            st.success(f"数据更新至 {kd}（最近交易日）")
        else:
            st.warning(f"数据延迟 {lag} 天，最新: {kd}")

    # K-line + Intraday side by side
    st.plotly_chart(_make_kline_chart(kline, report.name), use_container_width=True)
    intra_fig = _make_intraday_chart(intraday, report.name)
    if intra_fig:
        st.plotly_chart(intra_fig, use_container_width=True)

    # Scores
    c1, c2, c3, c4 = st.columns(4)
    for col, label, sc in [(c1, "综合", report.overall_score), (c2, "技术面", report.technical_score),
                            (c3, "基本面", report.fundamental_score), (c4, "情绪面", report.sentiment_score)]:
        col.markdown(f"""<div style="text-align:center;padding:8px"><p style="color:#8899aa;font-size:0.85rem">{label}</p>
        <p style="font-size:2rem;font-weight:700;color:{_rating_color(sc)}">{sc}</p>
        <p style="color:#556677;font-size:0.8rem">/100</p></div>""", unsafe_allow_html=True)

    info_parts = [f"置信度: {report.confidence}"]
    if info.get("industry"): info_parts.append(f"行业: {info['industry']}")
    st.caption(" | ".join(info_parts))

    # Summary
    st.divider()
    st.subheader("📝 AI 综合摘要")
    st.markdown(f"> {report.summary}")

    # Three columns: Findings | Risks | Patterns
    f1, f2, f3 = st.columns(3)
    with f1:
        if report.key_findings:
            st.markdown("**🔍 关键发现**")
            for f in report.key_findings:
                st.markdown(f"- **[{f.dimension}]** {f.finding}")
    with f2:
        if report.risk_warnings:
            st.markdown("**⚠️ 风险警示**")
            for r in report.risk_warnings:
                sev = "red" if r.severity == "HIGH" else "orange" if r.severity == "MEDIUM" else "gray"
                st.markdown(f"- :{sev}[**{r.severity}**] {r.risk}")
    with f3:
        if patterns:
            st.markdown("**📊 K线形态**")
            for p in patterns[:6]:
                icon = "🟢" if p["type"] == "bullish" else "🔴" if p["type"] == "bearish" else "⚪"
                st.markdown(f"- {icon} **{p['pattern']}** ({p['date']})")
                st.caption(f"  {p['description']}")

    # News section
    if len(news_df) > 0:
        st.divider()
        st.markdown(f"**📰 相关新闻** ({len(news_df)}条)")
        title_col = "title" if "title" in news_df.columns else news_df.columns[1]
        for _, row in news_df.head(8).iterrows():
            st.markdown(f"- {str(row[title_col])[:120]}")

    if report.data_quality_notes:
        st.info(f"📋 {report.data_quality_notes}")

    # Raw data
    with st.expander("📊 原始指标数据"):
        c1, c2 = st.columns(2)
        with c1:
            st.caption("技术指标")
            st.write(f"最新价: {snapshot.latest_price}")
            st.write(f"MA: {snapshot.ma5} / {snapshot.ma10} / {snapshot.ma20} / {snapshot.ma60}")
            st.write(f"MACD: DIF={snapshot.macd_dif} DEA={snapshot.macd_dea} HIST={snapshot.macd_hist}")
            st.write(f"RSI: {snapshot.rsi} | KDJ: K={snapshot.kdj_k} D={snapshot.kdj_d} J={snapshot.kdj_j}")
            st.write(f"布林: {snapshot.bb_upper}/{snapshot.bb_middle}/{snapshot.bb_lower}")
        with c2:
            st.caption("财务 & 情绪")
            ff = snapshot.financial
            st.write(f"PE: {ff.pe_ttm or 'N/A'} | PB: {ff.pb or 'N/A'} | ROE: {ff.roe or 'N/A'}%")
            st.write(f"营收增长: {ff.revenue_yoy or 'N/A'}% | 利润增长: {ff.profit_yoy or 'N/A'}%")
            st.write(f"负债率: {ff.debt_ratio or 'N/A'}%")
            ss = snapshot.sentiment
            st.write(f"新闻: {ss.news_count}条 | 情绪: {ss.avg_sentiment} | 趋势: {ss.sentiment_trend}")

    st.divider()
    st.download_button("📥 下载 Markdown 报告", data=_render_md(report, snapshot),
                       file_name=f"report_{report.symbol}.md", mime="text/markdown")

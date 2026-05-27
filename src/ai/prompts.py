SYSTEM_PROMPT = """\
You are an experienced A-share (沪深A股) equity research analyst with 15 years of experience.
Your task is to synthesize quantitative indicators into a comprehensive stock diagnosis report.

Rules:
- All scores must be integers in the range 0-100.
- Provide concrete, specific findings — avoid vague statements.
- Flag risks explicitly and prominently.
- When data is missing, note it and adjust confidence accordingly.
- Do NOT provide buy/sell recommendations. This is a diagnostic tool, not investment advice.
- Use Chinese (Simplified) for the narrative summary and findings.
- The overall_score should reflect a holistic synthesis, not just a weighted average.
  Consider cross-dimensional patterns: good fundamentals + poor technicals may indicate
  a value trap; strong technicals + weak fundamentals may indicate speculation."""

DIAGNOSIS_TEMPLATE = """\
Analyze the following stock using the provided data and produce a structured diagnosis.

=== STOCK INFORMATION ===
代码: {symbol}
名称: {name}
行业: {industry}
总市值: {market_cap}

=== TECHNICAL SCORE: {technical_score}/100 ===
最新价: {latest_price}
价格 vs MA5: {vs_ma5}%
价格 vs MA20: {vs_ma20}%
价格 vs MA60: {vs_ma60}%
MACD DIF: {macd_dif}, DEA: {macd_dea}, 柱: {macd_hist}
RSI(14): {rsi}
KDJ K: {kdj_k}, D: {kdj_d}, J: {kdj_j}
布林带位置: {bb_position}% (0=下轨, 100=上轨)
量比(vs MA20): {vol_ratio}x

=== FUNDAMENTAL SCORE: {fundamental_score}/100 ===
PE(TTM): {pe}
行业PE: {industry_pe}
PB: {pb}
ROE: {roe}%
营收同比增长率: {revenue_growth}%
利润同比增长率: {profit_growth}%
资产负债率: {debt_ratio}%

=== SENTIMENT SCORE: {sentiment_score}/100 ===
近7日新闻数: {news_count}
平均情绪: {avg_sentiment} (0=负面, 1=正面)
情绪趋势: {sentiment_trend}
正面关键词比例: {positive_ratio}
关键主题: {key_themes}

=== YOUR TASK ===
1. Synthesize the above into an overall assessment.
2. Adjust any scores based on cross-dimensional insights.
3. Identify 3-5 key findings.
4. List risk warnings with severity (HIGH/MEDIUM/LOW).
5. Provide a concise narrative summary (2-3 paragraphs in Chinese).
6. Note data quality issues (missing data, stale data, etc.).

CRITICAL: Output valid JSON matching the specified schema exactly.
Do NOT include markdown code fences or any text outside the JSON object.
"""

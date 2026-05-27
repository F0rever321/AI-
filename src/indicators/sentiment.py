import re
from collections import Counter

import pandas as pd

from src.data.schemas import SentimentResult

# Financial sentiment lexicon
POSITIVE_WORDS = {
    "增长", "盈利", "突破", "利好", "回购", "增持", "涨停", "大涨",
    "创新高", "业绩预增", "超预期", "中标", "签约", "分红", "派息",
    "扭亏", "扭亏为盈", "业绩改善", "积极", "稳健", "看好", "加码",
    "扩张", "升级", "授信", "订单", "合作", "战略", "领先", "首家",
}

NEGATIVE_WORDS = {
    "下跌", "亏损", "减持", "违规", "风险", "跌停", "大跌", "下滑",
    "预亏", "预降", "问询函", "监管函", "立案", "调查", "退市",
    "诉讼", "质押", "爆仓", "违约", "商誉减值", "资产减值", "停产",
    "被ST", "退市风险", "警示函", "处罚", "停产", "计提减值",
    "质押风险", "流动性", "债务", "重组", "退市风险警示",
}


def analyze_news_sentiment(news_df: pd.DataFrame, stock_name: str = "") -> SentimentResult:
    """Analyze sentiment from news headlines."""
    result = SentimentResult(symbol="")

    if news_df is None or news_df.empty:
        return result

    # Find the title column
    title_col = None
    for col in ["title", "标题", "content", "内容"]:
        if col in news_df.columns:
            title_col = col
            break
    if title_col is None:
        # Use the first string-heavy column
        for col in news_df.columns:
            if news_df[col].dtype == object:
                title_col = col
                break
    if title_col is None:
        return result

    texts = news_df[title_col].dropna().astype(str).tolist()
    if not texts:
        return result

    result.news_count = len(texts)

    # Keyword scoring
    scores = []
    all_themes = []
    for text in texts:
        pos_count = 0
        neg_count = 0
        for w in POSITIVE_WORDS:
            if w in text:
                pos_count += 1
                all_themes.append(w)
        for w in NEGATIVE_WORDS:
            if w in text:
                neg_count += 1
                all_themes.append(w)
        total = pos_count + neg_count
        if total > 0:
            s = pos_count / total
        else:
            s = 0.5  # neutral
        scores.append(s)

    if scores:
        result.avg_sentiment = round(sum(scores) / len(scores), 4)
        result.positive_ratio = round(sum(1 for s in scores if s > 0.5) / len(scores), 4)

    # Trend: compare first half vs second half
    half = len(scores) // 2
    if half > 1:
        early = sum(scores[:half]) / half
        late = sum(scores[half:]) / (len(scores) - half)
        diff = late - early
        if diff > 0.1:
            result.sentiment_trend = "improving"
        elif diff < -0.1:
            result.sentiment_trend = "deteriorating"
        else:
            result.sentiment_trend = "stable"

    # Key themes: top 5 most frequent keywords
    theme_counter = Counter(all_themes)
    result.key_themes = [w for w, _ in theme_counter.most_common(5)]

    return result

# 📊 AI 诊股模型

A 股智能诊断系统，从**技术面、基本面、情绪面**三个维度综合分析，由 AI 生成诊断报告。

## 功能

- **日K线图**：蜡烛图 + MA均线 + 成交量 + MACD/RSI/KDJ 全套指标
- **分时走势图**：当日5分钟粒度分时图
- **K线形态识别**：三个白武士、早晨之星、黄昏之星、吞没形态等9种形态
- **基本面分析**：PE/PB（财报自动计算）、ROE、营收/利润增长率、资产负债率
- **情绪分析**：财经新闻智能过滤 + 情感极性评分
- **AI 综合诊断**：DeepSeek 生成结构化报告（摘要、关键发现、风险警示）

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

```bash
cp .env.example .env
```

编辑 `.env`，填入你的 DeepSeek API Key（从 [platform.deepseek.com](https://platform.deepseek.com) 获取）：

```
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-你的key
DEEPSEEK_MODEL=deepseek-chat
```

也支持 Claude API：设置 `LLM_PROVIDER=anthropic` 并填入 `ANTHROPIC_API_KEY`。

### 3. 启动

```bash
streamlit run src/dashboard.py
```

浏览器打开 [http://localhost:8501](http://localhost:8501)。

### 命令行模式

```bash
# 完整 AI 诊股
python -m src.cli diagnose 000001

# 仅规则打分（不消耗API）
python -m src.cli score-only 600519

# 输出 Markdown 报告
python -m src.cli diagnose 000001 -o report.md
```

## 项目结构

```
stock-diagnosis/
├── config/settings.py          # 配置中心（Pydantic Settings）
├── src/
│   ├── data/fetcher.py         # 数据获取（新浪/东财/财新）
│   ├── indicators/
│   │   ├── technical.py        # MA/MACD/RSI/KDJ/布林带
│   │   ├── fundamental.py      # ROE/增长率/负债率
│   │   ├── sentiment.py        # 新闻情感分析
│   │   └── patterns.py         # K线形态识别
│   ├── scoring/                # 三维度打分器 + 加权聚合
│   ├── ai/                     # DeepSeek/Claude API 封装
│   ├── report/                 # 报告模型 + 渲染
│   ├── dashboard.py            # Streamlit Web 界面
│   ├── pipeline.py             # 端到端流水线
│   └── cli.py                  # 命令行入口
├── tests/                      # 单元测试
└── requirements.txt
```

## 数据源

| 数据 | 来源 | 说明 |
|------|------|------|
| 日K线 | 新浪财经 | 前复权 |
| 分时数据 | 新浪财经 | 5分钟粒度 |
| 财务指标 | 新浪财报 | ROE/增长率/负债率 |
| PE/PB | 财报自动计算 | PE=最新价÷每股收益 |
| 新闻 | 财新网 | 每日100条财经新闻 |
| 行业/市值 | 东方财富 | 需 push2.eastmoney.com 可访问 |

## 评分权重

| 维度 | 权重 | 信号数 |
|------|------|--------|
| 技术面 | 40% | 6项（MA/MACD/RSI/KDJ/布林/量价） |
| 基本面 | 35% | 5项（PE/PB/ROE/增长率/负债率） |
| 情绪面 | 25% | 4项（情感/趋势/新闻量/关键词） |

## 免责声明

本工具仅供学习和研究参考，不构成任何投资建议。股市有风险，投资需谨慎。

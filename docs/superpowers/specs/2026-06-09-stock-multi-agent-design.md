# Stock Multi-Agent Quantitative Analysis System — Design Spec

**Date:** 2026-06-09  
**Status:** Approved  

---

## Overview

A stock quantitative analysis system using Anthropic Claude API native Tool Use. Three independent specialist agents analyze a stock in parallel, then a Supervisor integrates their conclusions into a final investment recommendation. No shared context between agents.

---

## Architecture

### Data Flow

```
User inputs ticker
      │
      ▼
FastAPI /analyze/{ticker}
      │
      ▼
StockSupervisor.analyze()
      │
      ├─── ThreadPoolExecutor (parallel, max_workers=3)
      │         ├── QuantAgent.analyze()     ← independent messages list
      │         ├── StrategyAgent.analyze()  ← independent messages list
      │         └── NewsAgent.analyze()      ← independent messages list
      │
      ▼
Each agent runs ReAct loop (tool_use → tool_result → repeat until end_turn)
+ iterative refinement (up to 3 iterations, self-evaluation after each)
      │
      ▼
Supervisor receives three conclusion strings (no knowledge of agent process)
→ synthesizes into final recommendation
      │
      ▼
Returns JSON to frontend
```

### Agent Isolation Principle

Each agent has a completely independent `messages` list. Agents never share context. The Supervisor only receives three plain-text conclusion strings.

---

## Project Structure

```
stock_agent/
├── main.py                   ← CLI entry point
├── api.py                    ← FastAPI backend
├── agents/
│   ├── __init__.py
│   ├── supervisor.py         ← integrates three agent conclusions
│   ├── quant_agent.py        ← quantitative: indicators + backtest + Kelly
│   ├── strategy_agent.py     ← trend following vs mean reversion
│   └── news_agent.py         ← news scraping + sentiment analysis
├── tools/
│   ├── __init__.py
│   ├── data_tool.py          ← yfinance OHLCV
│   ├── quant_tools.py        ← technical indicators + backtest + Kelly
│   ├── strategy_tools.py     ← trend following + mean reversion strategies
│   └── news_tool.py          ← Google News RSS
├── frontend/
│   └── index.html            ← single-page frontend UI
├── .env
└── requirements.txt
```

---

## Agent Specifications

### QuantAgent (`agents/quant_agent.py`)

**Tools:** `get_stock_data`, `calculate_indicators`, `run_backtest`, `calculate_kelly`

**Mandatory sequence:**
1. `get_stock_data` — fetch OHLCV price data
2. `calculate_indicators` — RSI(14), MACD(12,26,9), MA20/MA60, Bollinger Bands(20,2), Z-Score, ATR
3. `run_backtest` — 5-year backtest with RSI+MACD+MA triple-confirmation strategy
4. `calculate_kelly` — position sizing using backtest win rate and avg win/loss

**Conclusion must include:** signal summary, annual return %, Sharpe ratio, max drawdown %, recommended position size %, stop loss level, confidence score (0-100)

---

### StrategyAgent (`agents/strategy_agent.py`)

**Tools:** `get_stock_data`, `run_trend_following`, `run_mean_reversion`

**Mandatory sequence:**
1. `get_stock_data`
2. `run_trend_following` — MA20/MA60 golden cross entry, death cross exit
3. `run_mean_reversion` — Z-Score < -1.5 entry, > 0.5 exit
4. Compare both: Sharpe ratio, win rate, max drawdown → recommend better strategy for current conditions

---

### NewsAgent (`agents/news_agent.py`)

**Tools:** `get_news_sentiment`

Fetches latest 5 Google News RSS headlines, classifies each as positive/negative/neutral using keyword matching. Returns overall sentiment (bullish/bearish/neutral) and sentiment score (0-100).

---

### Supervisor (`agents/supervisor.py`)

**No tools.** Receives three text conclusions only.

**Output format:**
1. Where agents agree (strong signals)
2. Where agents disagree (explain why)
3. Final recommendation: Buy / Hold / Sell
4. Recommended position size % and buy amount
5. Stop loss level
6. Overall confidence score (0-100)

---

## Tools Layer

### `tools/data_tool.py`

- `get_stock_data(ticker, period="5y") -> str`
- Uses `yfinance`. Supports US tickers (TSM) and TW tickers (2330.TW).
- Returns: latest price, period high/low, avg volume, last 5 closes, data count.

### `tools/quant_tools.py`

All functions return strings.

- `calculate_indicators(ticker) -> str` — RSI(14), MACD, MA20/MA60, Bollinger Bands(20,2), Z-Score, ATR with interpretation for each
- `run_backtest(ticker, period="5y") -> str` — RSI+MACD+MA triple-confirmation strategy. **Signal computed on close price; execution on next-day open (no lookahead bias).** Returns: trade count, win rate, avg profit per trade, annual return %, max drawdown %, Sharpe ratio (RF=4%), Buy&Hold annual return for comparison
- `calculate_kelly(win_rate, avg_win, avg_loss, total_capital=10000) -> str` — Half-Kelly position sizing. Returns: recommended position %, buy amount, stop loss (price - 2×ATR)
- `calculate_sharpe(ticker, period="5y") -> str` — auxiliary Sharpe and volatility stats

**Key formulas:**
- Sharpe: `(annual_return - 0.04) / (daily_std * sqrt(252))`
- Max drawdown: `min((cum_returns - cum_returns.cummax()) / cum_returns.cummax())`

### `tools/strategy_tools.py`

- `run_trend_following(ticker, period="5y") -> str` — MA golden/death cross strategy, same output metrics as backtest
- `run_mean_reversion(ticker, period="5y") -> str` — Z-Score threshold strategy, same output metrics

### `tools/news_tool.py`

- `get_news_sentiment(ticker, company_name="") -> str`
- Source: Google News RSS (`news.google.com/rss/search?q=...`), no API key required
- Returns: overall sentiment label, positive/negative/neutral counts, list of 5 headlines with individual sentiment tags

---

## Iterative Refinement Loop

Each agent self-evaluates after each ReAct loop iteration. Maximum 3 iterations.

```python
for i in range(MAX_ITERATIONS):  # MAX_ITERATIONS = 3
    result = run_react_loop(client, messages)
    eval_response = self_evaluate(client, result, checklist)
    if "COMPLETE" in eval_response:
        break
    messages.append({"role": "assistant", "content": result})
    messages.append({"role": "user", "content": f"請補充：{eval_response}"})
```

Self-evaluation checklist per agent:
- **QuantAgent:** indicators, annual return, Sharpe, max drawdown, Kelly sizing, confidence score
- **StrategyAgent:** both strategy backtests, comparison, recommendation
- **NewsAgent:** sentiment score, catalysts, risk factors

---

## Model

All agents and Supervisor use: **`claude-sonnet-4-6`**

All responses in Traditional Chinese (繁體中文).

---

## API (`api.py`)

| Endpoint | Description |
|---|---|
| `GET /analyze/{ticker}` | Full multi-agent analysis with backtest |
| `GET /price/{ticker}` | Current price + daily change % |
| `GET /watchlist` | Prices for TSM, NVDA, QQQ, 0050.TW, SPY |
| `GET /` | Serves frontend static files |

CORS: allow all origins (local development).

---

## Frontend (`frontend/index.html`)

Single-page HTML, Chart.js from cdnjs, no framework, no build tool.

**Layout: left sidebar (180px) + main panel (flex:1)**

**Left sidebar:**
- Watchlist: TSM, NVDA, QQQ, 0050.TW, SPY with price and change %
- Auto-refresh every 5 minutes via `/watchlist`
- Click any ticker to trigger analysis

**Main panel (top to bottom):**
1. Stock name + current price + price chart (1M/3M/1Y tabs)
   - Chart data fetched directly from Yahoo Finance chart API: `query1.finance.yahoo.com/v8/finance/chart/{ticker}`
2. 4-cell metrics: current price, daily change %, volume, 52-week high/low
3. Three agent status cards (side by side):
   - Loading state: "分析中..."
   - Complete state: "完成（迭代 N 次）" + conclusion text
4. Supervisor final conclusion (full text: Buy/Hold/Sell, confidence score, position sizing)
5. Bottom tabs: "技術指標" (Quant full conclusion) | "新聞情緒" (News full conclusion)
6. Order suggestion card: Strategy conclusion with Kelly position sizing

**Note:** All agent conclusions are LLM-generated Traditional Chinese text — displayed as-is, no structured parsing.

---

## Dependencies (`requirements.txt`)

```
anthropic
fastapi
uvicorn
yfinance
pandas
pandas-ta
numpy
requests
python-dotenv
```

Note: if `pandas-ta` errors, use `pip install pandas-ta==0.3.14b`

---

## Launch

```bash
# Install
pip install -r requirements.txt

# CLI
python main.py

# Web
uvicorn api:app --reload --port 8000
# Open http://localhost:8000
```

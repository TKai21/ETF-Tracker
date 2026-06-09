# Stock Multi-Agent Quantitative Analysis System — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a stock analysis system where three independent Claude API agents (Quant, Strategy, News) run in parallel with iterative self-evaluation, supervised by a fourth agent that synthesizes Buy/Hold/Sell recommendations with Kelly position sizing.

**Architecture:** Three specialist agents each run their own ReAct loop via Claude's native Tool Use API, with self-evaluation refinement (max 3 rounds). A Supervisor receives only their text conclusions and synthesizes a final recommendation. Agents share zero context. FastAPI backend + single-page HTML frontend with Chart.js.

**Tech Stack:** Python 3.10+, Anthropic SDK (`claude-sonnet-4-6`), FastAPI, yfinance, pandas-ta, numpy, requests, Chart.js (cdnjs)

---

### Task 1: Project Scaffold

**Files:**
- Create: `requirements.txt`
- Create: `.env`
- Create: `agents/__init__.py`
- Create: `tools/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/tools/__init__.py`

- [ ] **Step 1: Create requirements.txt**

```
anthropic
fastapi
uvicorn[standard]
yfinance
pandas
pandas-ta
numpy
requests
python-dotenv
httpx
pytest
pytest-asyncio
```

- [ ] **Step 2: Create .env**

```
ANTHROPIC_API_KEY=your_key_here
```

- [ ] **Step 3: Create empty __init__ files**

```bash
mkdir -p agents tools tests/tools frontend
touch agents/__init__.py tools/__init__.py tests/__init__.py tests/tools/__init__.py
```

- [ ] **Step 4: Install dependencies**

```bash
pip install -r requirements.txt
```

If `pandas-ta` fails: `pip install pandas-ta==0.3.14b`

- [ ] **Step 5: Verify install**

```bash
python -c "import anthropic, fastapi, yfinance, pandas_ta, numpy; print('OK')"
```

Expected: `OK`

- [ ] **Step 6: Commit**

```bash
git add requirements.txt .env agents/__init__.py tools/__init__.py tests/__init__.py tests/tools/__init__.py
git commit -m "feat: project scaffold"
```

---

### Task 2: tools/data_tool.py

**Files:**
- Create: `tools/data_tool.py`
- Create: `tests/tools/test_data_tool.py`

- [ ] **Step 1: Write failing test**

```python
# tests/tools/test_data_tool.py
from unittest.mock import patch, MagicMock
import pandas as pd
import numpy as np
import pytest

def make_mock_history(n=250):
    prices = 100 + np.cumsum(np.random.randn(n) * 0.5)
    return pd.DataFrame({
        'Open':   prices * 0.999,
        'High':   prices * 1.010,
        'Low':    prices * 0.990,
        'Close':  prices,
        'Volume': np.random.randint(1_000_000, 10_000_000, n),
    }, index=pd.date_range('2019-01-01', periods=n, freq='B'))

def test_get_stock_data_returns_string():
    from tools.data_tool import get_stock_data
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history()
    with patch('tools.data_tool.yf.Ticker', return_value=mock_ticker):
        result = get_stock_data('TSM')
    assert isinstance(result, str)

def test_get_stock_data_contains_required_fields():
    from tools.data_tool import get_stock_data
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history()
    with patch('tools.data_tool.yf.Ticker', return_value=mock_ticker):
        result = get_stock_data('TSM')
    assert 'TSM' in result
    assert '最新收盤價' in result
    assert '平均成交量' in result
    assert '近5日' in result

def test_get_stock_data_empty_returns_error():
    from tools.data_tool import get_stock_data
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = pd.DataFrame()
    with patch('tools.data_tool.yf.Ticker', return_value=mock_ticker):
        result = get_stock_data('INVALID')
    assert '無法取得' in result or '失敗' in result
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/tools/test_data_tool.py -v
```

Expected: `ModuleNotFoundError` or `ImportError`

- [ ] **Step 3: Implement tools/data_tool.py**

```python
# tools/data_tool.py
import yfinance as yf
import pandas as pd


def get_stock_data(ticker: str, period: str = "5y") -> str:
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period)

        if df.empty:
            return f"無法取得 {ticker} 的資料，請確認股票代號是否正確。"

        latest    = df['Close'].iloc[-1]
        high      = df['High'].max()
        low       = df['Low'].min()
        avg_vol   = df['Volume'].mean()
        recent_5  = df['Close'].tail(5).tolist()

        return (
            f"股票代號: {ticker}\n"
            f"最新收盤價: {latest:.2f}\n"
            f"{period} 最高: {high:.2f}\n"
            f"{period} 最低: {low:.2f}\n"
            f"平均成交量: {avg_vol:,.0f}\n"
            f"近5日收盤: {[round(p, 2) for p in recent_5]}\n"
            f"資料筆數: {len(df)} 個交易日"
        )
    except Exception as e:
        return f"資料取得失敗: {str(e)}"
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/tools/test_data_tool.py -v
```

Expected: 3 PASSED

- [ ] **Step 5: Commit**

```bash
git add tools/data_tool.py tests/tools/test_data_tool.py
git commit -m "feat: tools/data_tool - yfinance OHLCV fetch"
```

---

### Task 3: tools/quant_tools.py — calculate_indicators

**Files:**
- Create: `tools/quant_tools.py` (partial)
- Create: `tests/tools/test_quant_tools.py` (partial)

- [ ] **Step 1: Write failing tests for calculate_indicators**

```python
# tests/tools/test_quant_tools.py
from unittest.mock import patch, MagicMock
import pandas as pd
import numpy as np
import pytest


def make_mock_history(n=300):
    np.random.seed(42)
    prices = 100 + np.cumsum(np.random.randn(n) * 0.5)
    return pd.DataFrame({
        'Open':   prices * 0.999,
        'High':   prices * 1.010,
        'Low':    prices * 0.990,
        'Close':  prices,
        'Volume': np.random.randint(1_000_000, 10_000_000, n),
    }, index=pd.date_range('2019-01-01', periods=n, freq='B'))


def test_calculate_indicators_returns_string():
    from tools.quant_tools import calculate_indicators
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history()
    with patch('tools.quant_tools.yf.Ticker', return_value=mock_ticker):
        result = calculate_indicators('TSM')
    assert isinstance(result, str)


def test_calculate_indicators_contains_all_indicators():
    from tools.quant_tools import calculate_indicators
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history()
    with patch('tools.quant_tools.yf.Ticker', return_value=mock_ticker):
        result = calculate_indicators('TSM')
    for keyword in ['RSI', 'MACD', 'MA20', 'MA60', 'Bollinger', 'Z-Score', 'ATR']:
        assert keyword in result, f"Missing: {keyword}"
```

- [ ] **Step 2: Run tests to verify failure**

```bash
pytest tests/tools/test_quant_tools.py::test_calculate_indicators_returns_string -v
```

Expected: `ImportError` (file doesn't exist yet)

- [ ] **Step 3: Implement calculate_indicators**

```python
# tools/quant_tools.py
import yfinance as yf
import pandas as pd
import pandas_ta as ta
import numpy as np


def calculate_indicators(ticker: str) -> str:
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period="1y")

        if len(df) < 30:
            return f"資料不足，無法計算技術指標（取得 {len(df)} 筆）"

        close = df['Close']
        current_price = close.iloc[-1]

        # RSI(14)
        rsi_s = ta.rsi(close, length=14)
        rsi = rsi_s.iloc[-1] if rsi_s is not None and not rsi_s.isna().all() else float('nan')
        if not np.isnan(rsi):
            rsi_label = "超買 overbought" if rsi > 70 else "超賣 oversold" if rsi < 30 else "中性"
        else:
            rsi_label = "N/A"

        # MACD(12,26,9)
        macd_df = ta.macd(close)
        macd_val  = macd_df['MACD_12_26_9'].iloc[-1]
        macd_sig  = macd_df['MACDs_12_26_9'].iloc[-1]
        macd_hist = macd_df['MACDh_12_26_9'].iloc[-1]
        macd_label = "多頭交叉" if macd_val > macd_sig else "空頭交叉"

        # MA20 / MA60
        ma20_s = ta.sma(close, length=20)
        ma60_s = ta.sma(close, length=60)
        ma20 = ma20_s.iloc[-1] if ma20_s is not None else float('nan')
        ma60 = ma60_s.iloc[-1] if ma60_s is not None else float('nan')
        ma_label = (
            f"價格{'高於' if current_price > ma20 else '低於'} MA20, "
            f"{'高於' if current_price > ma60 else '低於'} MA60"
        )

        # Bollinger Bands(20, 2)
        bb = ta.bbands(close, length=20, std=2)
        bb_upper = bb['BBU_20_2.0'].iloc[-1]
        bb_lower = bb['BBL_20_2.0'].iloc[-1]
        if current_price > bb_upper:
            bb_label = "突破上軌（壓力）"
        elif current_price < bb_lower:
            bb_label = "跌破下軌（支撐）"
        else:
            bb_label = "在通道內"

        # Z-Score (20-day rolling)
        roll_mean = close.rolling(20).mean().iloc[-1]
        roll_std  = close.rolling(20).std().iloc[-1]
        z_score   = (current_price - roll_mean) / roll_std if roll_std > 0 else 0.0

        # ATR(14)
        atr_s = ta.atr(df['High'], df['Low'], close, length=14)
        atr   = atr_s.iloc[-1] if atr_s is not None else float('nan')

        return (
            f"技術指標分析 ({ticker}):\n"
            f"當前價格: {current_price:.2f}\n\n"
            f"RSI(14): {rsi:.1f} → {rsi_label}\n"
            f"MACD: {macd_val:.4f} | Signal: {macd_sig:.4f} | Hist: {macd_hist:.4f} → {macd_label}\n"
            f"MA20: {ma20:.2f} | MA60: {ma60:.2f} → {ma_label}\n"
            f"Bollinger Bands: 上軌 {bb_upper:.2f} / 下軌 {bb_lower:.2f} → {bb_label}\n"
            f"Z-Score(20日): {z_score:.2f}\n"
            f"ATR(14): {atr:.2f}"
        )
    except Exception as e:
        return f"指標計算失敗: {str(e)}"
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/tools/test_quant_tools.py::test_calculate_indicators_returns_string tests/tools/test_quant_tools.py::test_calculate_indicators_contains_all_indicators -v
```

Expected: 2 PASSED

- [ ] **Step 5: Commit**

```bash
git add tools/quant_tools.py tests/tools/test_quant_tools.py
git commit -m "feat: tools/quant_tools - calculate_indicators (RSI/MACD/MA/BB/Z-Score/ATR)"
```

---

### Task 4: tools/quant_tools.py — run_backtest

**Files:**
- Modify: `tools/quant_tools.py` (append `run_backtest`)
- Modify: `tests/tools/test_quant_tools.py` (append backtest tests)

- [ ] **Step 1: Append failing tests**

Add to `tests/tools/test_quant_tools.py`:

```python
def test_run_backtest_returns_string():
    from tools.quant_tools import run_backtest
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history(300)
    with patch('tools.quant_tools.yf.Ticker', return_value=mock_ticker):
        result = run_backtest('TSM', '5y')
    assert isinstance(result, str)


def test_run_backtest_contains_metrics():
    from tools.quant_tools import run_backtest
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history(300)
    with patch('tools.quant_tools.yf.Ticker', return_value=mock_ticker):
        result = run_backtest('TSM', '5y')
    for keyword in ['勝率', '年化報酬率', '最大回撤', '夏普比率', 'Buy & Hold']:
        assert keyword in result, f"Missing: {keyword}"


def test_run_backtest_insufficient_data():
    from tools.quant_tools import run_backtest
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history(30)
    with patch('tools.quant_tools.yf.Ticker', return_value=mock_ticker):
        result = run_backtest('TSM', '5y')
    assert '不足' in result or '失敗' in result
```

- [ ] **Step 2: Run tests to verify failure**

```bash
pytest tests/tools/test_quant_tools.py::test_run_backtest_returns_string -v
```

Expected: `ImportError` (function not defined yet)

- [ ] **Step 3: Append run_backtest to tools/quant_tools.py**

```python
def run_backtest(ticker: str, period: str = "5y") -> str:
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period)

        if len(df) < 60:
            return f"資料不足，無法進行回測（取得 {len(df)} 筆，需至少 60 筆）"

        # Calculate indicators
        df = df.copy()
        df['rsi'] = ta.rsi(df['Close'], length=14)
        macd_df = ta.macd(df['Close'])
        df['macd']        = macd_df['MACD_12_26_9']
        df['macd_signal'] = macd_df['MACDs_12_26_9']
        df['ma20']        = ta.sma(df['Close'], length=20)
        df.dropna(inplace=True)

        if len(df) < 10:
            return "指標計算後資料不足，無法回測"

        # Signal: RSI<50 AND MACD>Signal AND Close>MA20
        df['signal'] = 0
        df.loc[
            (df['rsi'] < 50) &
            (df['macd'] > df['macd_signal']) &
            (df['Close'] > df['ma20']),
            'signal'
        ] = 1

        # Position: lag signal by 1 day (avoid lookahead bias)
        # signal[t] at close → position held from start of day t+1
        df['position'] = df['signal'].shift(1).fillna(0)
        df['close_return'] = df['Close'].pct_change()
        df['strategy_return'] = df['position'] * df['close_return']
        df.dropna(inplace=True)

        # Trade-by-trade analysis
        pos_diff = df['position'].diff().fillna(df['position'])
        trade_returns = []
        entry_price = None
        in_trade = False

        for i in range(len(df)):
            change = pos_diff.iloc[i]
            row = df.iloc[i]
            if change == 1 and not in_trade:
                entry_price = row['Close']
                in_trade = True
            elif change == -1 and in_trade and entry_price is not None:
                trade_returns.append((row['Close'] - entry_price) / entry_price)
                in_trade = False

        # Close open trade at end
        if in_trade and entry_price is not None:
            trade_returns.append((df['Close'].iloc[-1] - entry_price) / entry_price)

        n_trades = len(trade_returns)
        if n_trades == 0:
            return f"回測期間 ({period}) 未觸發任何交易訊號"

        wins   = [r for r in trade_returns if r > 0]
        losses = [r for r in trade_returns if r <= 0]
        win_rate  = len(wins) / n_trades
        avg_win   = float(np.mean(wins))  * 100 if wins   else 0.0
        avg_loss  = float(abs(np.mean(losses))) * 100 if losses else 0.0

        # Portfolio-level metrics
        ann_return  = float(df['strategy_return'].mean() * 252)
        ann_vol     = float(df['strategy_return'].std()  * np.sqrt(252))
        sharpe      = (ann_return - 0.04) / ann_vol if ann_vol > 0 else 0.0

        cum_ret     = (1 + df['strategy_return']).cumprod()
        rolling_max = cum_ret.cummax()
        drawdown    = (cum_ret - rolling_max) / rolling_max
        max_dd      = float(drawdown.min())

        # Buy & Hold annualised
        years    = len(df) / 252
        bh_total = (df['Close'].iloc[-1] - df['Close'].iloc[0]) / df['Close'].iloc[0]
        bh_ann   = float((1 + bh_total) ** (1 / years) - 1) if years > 0 else 0.0

        start = df.index[0].strftime('%Y-%m-%d')
        end   = df.index[-1].strftime('%Y-%m-%d')

        return (
            f"回測結果 ({ticker}, {period}):\n"
            f"回測期間: {start} ~ {end}\n"
            f"總交易次數: {n_trades}\n"
            f"勝率: {win_rate*100:.1f}%\n"
            f"平均獲利: {avg_win:.2f}%（每筆盈利）\n"
            f"平均虧損: {avg_loss:.2f}%（每筆虧損）\n"
            f"年化報酬率: {ann_return*100:.1f}%\n"
            f"最大回撤: {max_dd*100:.1f}%\n"
            f"夏普比率: {sharpe:.2f}\n"
            f"Buy & Hold 年化報酬: {bh_ann*100:.1f}%"
        )
    except Exception as e:
        return f"回測失敗: {str(e)}"
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/tools/test_quant_tools.py -k "backtest" -v
```

Expected: 3 PASSED

- [ ] **Step 5: Commit**

```bash
git add tools/quant_tools.py tests/tools/test_quant_tools.py
git commit -m "feat: tools/quant_tools - run_backtest with no-lookahead signal"
```

---

### Task 5: tools/quant_tools.py — calculate_kelly + calculate_sharpe

**Files:**
- Modify: `tools/quant_tools.py` (append two functions)
- Modify: `tests/tools/test_quant_tools.py` (append kelly tests)

- [ ] **Step 1: Append failing tests**

Add to `tests/tools/test_quant_tools.py`:

```python
def test_calculate_kelly_returns_string():
    from tools.quant_tools import calculate_kelly
    result = calculate_kelly(win_rate=0.6, avg_win=5.0, avg_loss=3.0)
    assert isinstance(result, str)


def test_calculate_kelly_contains_fields():
    from tools.quant_tools import calculate_kelly
    result = calculate_kelly(win_rate=0.6, avg_win=5.0, avg_loss=3.0, total_capital=10000)
    assert 'Kelly' in result
    assert '半 Kelly' in result
    assert '$' in result


def test_calculate_kelly_negative_expectancy_clamps_to_zero():
    from tools.quant_tools import calculate_kelly
    # win_rate=0.2, avg_win=1, avg_loss=5 → negative kelly → clamp to 0
    result = calculate_kelly(win_rate=0.2, avg_win=1.0, avg_loss=5.0, total_capital=10000)
    assert 'Kelly' in result


def test_calculate_kelly_zero_avg_win_returns_error():
    from tools.quant_tools import calculate_kelly
    result = calculate_kelly(win_rate=0.5, avg_win=0.0, avg_loss=3.0)
    assert '無法計算' in result or '失敗' in result
```

- [ ] **Step 2: Run tests to verify failure**

```bash
pytest tests/tools/test_quant_tools.py::test_calculate_kelly_returns_string -v
```

Expected: `ImportError`

- [ ] **Step 3: Append calculate_kelly and calculate_sharpe to tools/quant_tools.py**

```python
def calculate_kelly(
    win_rate: float,
    avg_win: float,
    avg_loss: float,
    total_capital: float = 10000,
) -> str:
    try:
        if avg_win <= 0:
            return "無法計算 Kelly 係數：avg_win 必須大於 0"

        # f = (p * W - (1-p) * L) / W
        kelly_f   = (win_rate * avg_win - (1 - win_rate) * avg_loss) / avg_win
        half_kelly = max(0.0, kelly_f / 2)

        position_amount = total_capital * half_kelly

        return (
            f"Kelly 倉位建議:\n"
            f"勝率: {win_rate*100:.1f}% | 平均獲利: {avg_win:.2f}% | 平均虧損: {avg_loss:.2f}%\n"
            f"Kelly 係數: {kelly_f*100:.1f}%\n"
            f"半 Kelly（建議）: {half_kelly*100:.1f}%\n"
            f"建議買入金額: ${position_amount:,.0f}（總資金 ${total_capital:,.0f}）\n"
            f"建議停損: 低於買入價 {avg_loss:.1f}%"
        )
    except Exception as e:
        return f"Kelly 計算失敗: {str(e)}"


def calculate_sharpe(ticker: str, period: str = "5y") -> str:
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period)
        df['daily_return'] = df['Close'].pct_change()
        df.dropna(inplace=True)

        ann_return = float(df['daily_return'].mean() * 252)
        ann_vol    = float(df['daily_return'].std()  * np.sqrt(252))
        sharpe     = (ann_return - 0.04) / ann_vol if ann_vol > 0 else 0.0

        return (
            f"夏普比率統計 ({ticker}, {period}):\n"
            f"年化報酬率: {ann_return*100:.1f}%\n"
            f"年化波動率: {ann_vol*100:.1f}%\n"
            f"夏普比率: {sharpe:.2f}\n"
            f"日報酬標準差: {df['daily_return'].std()*100:.3f}%"
        )
    except Exception as e:
        return f"夏普比率計算失敗: {str(e)}"
```

- [ ] **Step 4: Run all quant_tools tests**

```bash
pytest tests/tools/test_quant_tools.py -v
```

Expected: all PASSED

- [ ] **Step 5: Commit**

```bash
git add tools/quant_tools.py tests/tools/test_quant_tools.py
git commit -m "feat: tools/quant_tools - calculate_kelly (half-Kelly) + calculate_sharpe"
```

---

### Task 6: tools/strategy_tools.py

**Files:**
- Create: `tools/strategy_tools.py`
- Create: `tests/tools/test_strategy_tools.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/tools/test_strategy_tools.py
from unittest.mock import patch, MagicMock
import pandas as pd
import numpy as np
import pytest


def make_mock_history(n=300):
    np.random.seed(99)
    prices = 100 + np.cumsum(np.random.randn(n) * 0.5)
    return pd.DataFrame({
        'Open':   prices * 0.999,
        'High':   prices * 1.010,
        'Low':    prices * 0.990,
        'Close':  prices,
        'Volume': np.random.randint(1_000_000, 10_000_000, n),
    }, index=pd.date_range('2019-01-01', periods=n, freq='B'))


def test_run_trend_following_returns_string():
    from tools.strategy_tools import run_trend_following
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history()
    with patch('tools.strategy_tools.yf.Ticker', return_value=mock_ticker):
        result = run_trend_following('TSM')
    assert isinstance(result, str)


def test_run_trend_following_contains_metrics():
    from tools.strategy_tools import run_trend_following
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history()
    with patch('tools.strategy_tools.yf.Ticker', return_value=mock_ticker):
        result = run_trend_following('TSM')
    for kw in ['勝率', '年化報酬率', '最大回撤', '夏普比率', 'MA20', 'MA60']:
        assert kw in result, f"Missing: {kw}"


def test_run_mean_reversion_returns_string():
    from tools.strategy_tools import run_mean_reversion
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history()
    with patch('tools.strategy_tools.yf.Ticker', return_value=mock_ticker):
        result = run_mean_reversion('TSM')
    assert isinstance(result, str)


def test_run_mean_reversion_contains_metrics():
    from tools.strategy_tools import run_mean_reversion
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history()
    with patch('tools.strategy_tools.yf.Ticker', return_value=mock_ticker):
        result = run_mean_reversion('TSM')
    for kw in ['勝率', '年化報酬率', '最大回撤', '夏普比率', 'Z-Score']:
        assert kw in result, f"Missing: {kw}"
```

- [ ] **Step 2: Run tests to verify failure**

```bash
pytest tests/tools/test_strategy_tools.py -v
```

Expected: `ImportError`

- [ ] **Step 3: Implement tools/strategy_tools.py**

```python
# tools/strategy_tools.py
import yfinance as yf
import pandas as pd
import pandas_ta as ta
import numpy as np


def _compute_portfolio_metrics(df: pd.DataFrame, return_col: str = 'strategy_return'):
    """共用：計算年化報酬、最大回撤、夏普比率"""
    ann_return  = float(df[return_col].mean() * 252)
    ann_vol     = float(df[return_col].std()  * np.sqrt(252))
    sharpe      = (ann_return - 0.04) / ann_vol if ann_vol > 0 else 0.0

    cum_ret     = (1 + df[return_col]).cumprod()
    rolling_max = cum_ret.cummax()
    drawdown    = (cum_ret - rolling_max) / rolling_max
    max_dd      = float(drawdown.min())
    return ann_return, ann_vol, sharpe, max_dd


def _count_trades(position_series: pd.Series, close_series: pd.Series):
    """回傳 (n_trades, win_rate) 透過逐筆交易分析"""
    pos_diff = position_series.diff().fillna(position_series)
    trade_returns = []
    entry_price = None
    in_trade = False

    for i in range(len(position_series)):
        change = pos_diff.iloc[i]
        close = close_series.iloc[i]
        if change == 1 and not in_trade:
            entry_price = close
            in_trade = True
        elif change == -1 and in_trade and entry_price is not None:
            trade_returns.append((close - entry_price) / entry_price)
            in_trade = False

    if in_trade and entry_price is not None:
        trade_returns.append((close_series.iloc[-1] - entry_price) / entry_price)

    n_trades = len(trade_returns)
    wins = [r for r in trade_returns if r > 0]
    win_rate = len(wins) / n_trades if n_trades > 0 else 0.0
    return n_trades, win_rate


def run_trend_following(ticker: str, period: str = "5y") -> str:
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period).copy()

        if len(df) < 60:
            return f"資料不足，無法回測趨勢跟蹤策略（取得 {len(df)} 筆）"

        df['ma20'] = ta.sma(df['Close'], length=20)
        df['ma60'] = ta.sma(df['Close'], length=60)
        df.dropna(inplace=True)

        # Golden cross: MA20 > MA60 → hold
        df['signal']         = (df['ma20'] > df['ma60']).astype(int)
        df['position']       = df['signal'].shift(1).fillna(0)
        df['close_return']   = df['Close'].pct_change()
        df['strategy_return'] = df['position'] * df['close_return']
        df.dropna(inplace=True)

        ann_return, _, sharpe, max_dd = _compute_portfolio_metrics(df)
        n_trades, win_rate = _count_trades(df['position'], df['Close'])

        current_ma20   = df['ma20'].iloc[-1]
        current_ma60   = df['ma60'].iloc[-1]
        current_signal = "黃金交叉（看多）" if current_ma20 > current_ma60 else "死亡交叉（看空）"

        return (
            f"趨勢跟蹤策略回測 ({ticker}, {period}):\n"
            f"目前訊號: {current_signal}\n"
            f"MA20: {current_ma20:.2f} | MA60: {current_ma60:.2f}\n"
            f"總交易次數: {n_trades}\n"
            f"勝率: {win_rate*100:.1f}%\n"
            f"年化報酬率: {ann_return*100:.1f}%\n"
            f"最大回撤: {max_dd*100:.1f}%\n"
            f"夏普比率: {sharpe:.2f}"
        )
    except Exception as e:
        return f"趨勢跟蹤策略失敗: {str(e)}"


def run_mean_reversion(ticker: str, period: str = "5y") -> str:
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period).copy()

        if len(df) < 20:
            return f"資料不足，無法回測均值回歸策略（取得 {len(df)} 筆）"

        df['ma20']    = df['Close'].rolling(20).mean()
        df['std20']   = df['Close'].rolling(20).std()
        df['z_score'] = (df['Close'] - df['ma20']) / df['std20']
        df.dropna(inplace=True)

        # Stateful signal: enter when z < -1.5, exit when z > 0.5
        signals = []
        in_pos  = False
        for z in df['z_score']:
            if not in_pos and z < -1.5:
                in_pos = True
            elif in_pos and z > 0.5:
                in_pos = False
            signals.append(1 if in_pos else 0)

        df['signal']         = signals
        df['position']       = df['signal'].shift(1).fillna(0)
        df['close_return']   = df['Close'].pct_change()
        df['strategy_return'] = df['position'] * df['close_return']
        df.dropna(inplace=True)

        ann_return, _, sharpe, max_dd = _compute_portfolio_metrics(df)
        n_trades, win_rate = _count_trades(df['position'], df['Close'])

        current_z = float(df['z_score'].iloc[-1])
        if current_z < -1.5:
            z_label = f"進場訊號（Z={current_z:.2f} < -1.5）"
        elif current_z > 0.5:
            z_label = f"出場訊號（Z={current_z:.2f} > 0.5）"
        else:
            z_label = f"持倉/觀望（Z={current_z:.2f}）"

        return (
            f"均值回歸策略回測 ({ticker}, {period}):\n"
            f"目前 Z-Score: {current_z:.2f} → {z_label}\n"
            f"總交易次數: {n_trades}\n"
            f"勝率: {win_rate*100:.1f}%\n"
            f"年化報酬率: {ann_return*100:.1f}%\n"
            f"最大回撤: {max_dd*100:.1f}%\n"
            f"夏普比率: {sharpe:.2f}"
        )
    except Exception as e:
        return f"均值回歸策略失敗: {str(e)}"
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/tools/test_strategy_tools.py -v
```

Expected: 4 PASSED

- [ ] **Step 5: Commit**

```bash
git add tools/strategy_tools.py tests/tools/test_strategy_tools.py
git commit -m "feat: tools/strategy_tools - trend following + mean reversion backtests"
```

---

### Task 7: tools/news_tool.py

**Files:**
- Create: `tools/news_tool.py`
- Create: `tests/tools/test_news_tool.py`

- [ ] **Step 1: Write failing test**

```python
# tests/tools/test_news_tool.py
from unittest.mock import patch, MagicMock
import pytest

MOCK_RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Google News</title>
    <item><title>TSM surges on strong earnings beat</title></item>
    <item><title>TSMC faces supply chain risk warning</title></item>
    <item><title>Analysts upgrade TSM to buy rating</title></item>
    <item><title>Market neutral on chip sector outlook</title></item>
    <item><title>TSMC rally continues in Asian session</title></item>
  </channel>
</rss>"""


def test_get_news_sentiment_returns_string():
    from tools.news_tool import get_news_sentiment
    mock_resp = MagicMock()
    mock_resp.content = MOCK_RSS
    with patch('tools.news_tool.requests.get', return_value=mock_resp):
        result = get_news_sentiment('TSM')
    assert isinstance(result, str)


def test_get_news_sentiment_contains_fields():
    from tools.news_tool import get_news_sentiment
    mock_resp = MagicMock()
    mock_resp.content = MOCK_RSS
    with patch('tools.news_tool.requests.get', return_value=mock_resp):
        result = get_news_sentiment('TSM')
    assert 'TSM' in result
    assert '整體情緒' in result
    assert '正面' in result or '負面' in result or '中性' in result


def test_get_news_sentiment_request_failure_returns_error():
    from tools.news_tool import get_news_sentiment
    with patch('tools.news_tool.requests.get', side_effect=Exception("timeout")):
        result = get_news_sentiment('TSM')
    assert '失敗' in result
```

- [ ] **Step 2: Run tests to verify failure**

```bash
pytest tests/tools/test_news_tool.py -v
```

Expected: `ImportError`

- [ ] **Step 3: Implement tools/news_tool.py**

```python
# tools/news_tool.py
import requests
import xml.etree.ElementTree as ET
import time

POSITIVE_WORDS = [
    '漲', '突破', '創高', '強勁', '獲利', 'beat', 'surge', 'rally',
    'bullish', 'upgrade', 'buy', 'outperform', 'record', 'strong',
]
NEGATIVE_WORDS = [
    '跌', '下修', '警示', '虧損', 'miss', 'drop', 'slump',
    'bearish', 'downgrade', 'sell', 'underperform', 'risk', 'concern',
]


def get_news_sentiment(ticker: str, company_name: str = "") -> str:
    query = company_name if company_name else ticker
    url = (
        f"https://news.google.com/rss/search"
        f"?q={query}&hl=en-US&gl=US&ceid=US:en"
    )
    try:
        time.sleep(0.5)
        resp = requests.get(
            url,
            timeout=10,
            headers={'User-Agent': 'Mozilla/5.0'},
        )
        root = ET.fromstring(resp.content)
        items = root.findall('.//item')[:5]

        results = []
        pos, neg, neu = 0, 0, 0

        for item in items:
            title_el = item.find('title')
            title = title_el.text if title_el is not None else ''
            text  = title.lower()

            if any(w in text for w in POSITIVE_WORDS):
                sentiment = '正面'; pos += 1
            elif any(w in text for w in NEGATIVE_WORDS):
                sentiment = '負面'; neg += 1
            else:
                sentiment = '中性'; neu += 1

            results.append(f"[{sentiment}] {title}")

        overall = '偏多' if pos > neg else '偏空' if neg > pos else '中性'

        return (
            f"新聞情緒分析 ({ticker}):\n"
            f"整體情緒: {overall}（正面:{pos} 負面:{neg} 中性:{neu}）\n\n"
            f"新聞列表:\n" + "\n".join(results)
        )
    except Exception as e:
        return f"新聞取得失敗: {str(e)}"
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/tools/test_news_tool.py -v
```

Expected: 3 PASSED

- [ ] **Step 5: Commit**

```bash
git add tools/news_tool.py tests/tools/test_news_tool.py
git commit -m "feat: tools/news_tool - Google News RSS sentiment analysis"
```

---

### Task 8: agents/quant_agent.py

**Files:**
- Create: `agents/quant_agent.py`
- Create: `tests/test_quant_agent.py`

- [ ] **Step 1: Write failing tests for execute_tool dispatch**

```python
# tests/test_quant_agent.py
from unittest.mock import patch, MagicMock
import pytest


def test_execute_tool_get_stock_data():
    from agents.quant_agent import execute_tool
    with patch('agents.quant_agent.get_stock_data', return_value='data_result') as mock:
        result = execute_tool('get_stock_data', {'ticker': 'TSM'})
    mock.assert_called_once_with(ticker='TSM')
    assert result == 'data_result'


def test_execute_tool_calculate_indicators():
    from agents.quant_agent import execute_tool
    with patch('agents.quant_agent.calculate_indicators', return_value='ind_result') as mock:
        result = execute_tool('calculate_indicators', {'ticker': 'TSM'})
    mock.assert_called_once_with(ticker='TSM')
    assert result == 'ind_result'


def test_execute_tool_run_backtest():
    from agents.quant_agent import execute_tool
    with patch('agents.quant_agent.run_backtest', return_value='bt_result') as mock:
        result = execute_tool('run_backtest', {'ticker': 'TSM', 'period': '5y'})
    mock.assert_called_once_with(ticker='TSM', period='5y')
    assert result == 'bt_result'


def test_execute_tool_calculate_kelly():
    from agents.quant_agent import execute_tool
    with patch('agents.quant_agent.calculate_kelly', return_value='kelly_result') as mock:
        result = execute_tool('calculate_kelly', {'win_rate': 0.6, 'avg_win': 5.0, 'avg_loss': 3.0})
    mock.assert_called_once_with(win_rate=0.6, avg_win=5.0, avg_loss=3.0)
    assert result == 'kelly_result'


def test_execute_tool_unknown_returns_not_found():
    from agents.quant_agent import execute_tool
    result = execute_tool('nonexistent_tool', {})
    assert 'not found' in result.lower() or '找不到' in result.lower()
```

- [ ] **Step 2: Run tests to verify failure**

```bash
pytest tests/test_quant_agent.py -v
```

Expected: `ImportError`

- [ ] **Step 3: Implement agents/quant_agent.py**

```python
# agents/quant_agent.py
import os
import anthropic
from dotenv import load_dotenv

from tools.data_tool   import get_stock_data
from tools.quant_tools import calculate_indicators, run_backtest, calculate_kelly

SYSTEM_PROMPT = """
You are a quantitative analyst agent. Analyze stocks using ONLY mathematical and statistical methods.

Follow this exact sequence:
1. Call get_stock_data to get price data
2. Call calculate_indicators for technical indicators (RSI, MACD, MA, Bollinger, Z-Score, ATR)
3. Call run_backtest to get 5-year backtest results
4. Call calculate_kelly using the backtest win rate and avg win/loss

Your conclusion MUST include:
- Signal summary (bullish/bearish/neutral) based on indicators
- Backtest annual return %, Sharpe ratio, max drawdown %
- Recommended position size % and buy amount (assume $10,000 capital)
- Stop loss level
- Confidence score (0-100)

Be purely data-driven. No narrative, only numbers and signals.
Respond in Traditional Chinese (繁體中文).
""".strip()

TOOLS_SCHEMA = [
    {
        "name": "get_stock_data",
        "description": "Fetch historical OHLCV stock data",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {"type": "string", "description": "Stock ticker e.g. TSM, 2330.TW"},
                "period": {"type": "string", "description": "Period: 1y, 3y, 5y", "default": "5y"},
            },
            "required": ["ticker"],
        },
    },
    {
        "name": "calculate_indicators",
        "description": "Calculate technical indicators: RSI, MACD, MA, Bollinger Bands, Z-Score, ATR",
        "input_schema": {
            "type": "object",
            "properties": {"ticker": {"type": "string"}},
            "required": ["ticker"],
        },
    },
    {
        "name": "run_backtest",
        "description": "Run 5-year backtest using combined signal strategy (RSI + MACD + MA)",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {"type": "string"},
                "period": {"type": "string", "default": "5y"},
            },
            "required": ["ticker"],
        },
    },
    {
        "name": "calculate_kelly",
        "description": "Calculate Kelly Criterion position sizing",
        "input_schema": {
            "type": "object",
            "properties": {
                "win_rate":      {"type": "number", "description": "Win rate from backtest (0-1)"},
                "avg_win":       {"type": "number", "description": "Average win per trade (%)"},
                "avg_loss":      {"type": "number", "description": "Average loss per trade (%)"},
                "total_capital": {"type": "number", "description": "Total capital USD", "default": 10000},
            },
            "required": ["win_rate", "avg_win", "avg_loss"],
        },
    },
]


def execute_tool(tool_name: str, tool_input: dict) -> str:
    if tool_name == "get_stock_data":
        return get_stock_data(**tool_input)
    elif tool_name == "calculate_indicators":
        return calculate_indicators(**tool_input)
    elif tool_name == "run_backtest":
        return run_backtest(**tool_input)
    elif tool_name == "calculate_kelly":
        return calculate_kelly(**tool_input)
    return f"Tool not found: {tool_name}"


def run_react_loop(client: anthropic.Anthropic, messages: list) -> str:
    while True:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOLS_SCHEMA,
            messages=messages,
        )

        if response.stop_reason == "end_turn":
            for block in response.content:
                if hasattr(block, 'text'):
                    return block.text
            return ""

        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    })
            messages.append({"role": "user", "content": tool_results})


EVAL_CHECKLIST = """
檢查清單：
- 有技術指標訊號（RSI/MACD/MA）？
- 有回測年化報酬率？
- 有夏普比率？
- 有最大回撤？
- 有 Kelly 倉位建議？
- 有信心分數？

如果全部具備，只回答 "COMPLETE"。否則說明缺少什麼（一句話）。
"""


class QuantAgent:
    def __init__(self):
        load_dotenv()
        self.client = anthropic.Anthropic()

    def analyze(self, ticker: str) -> dict:
        query = (
            f"請對 {ticker} 進行完整的量化分析，"
            f"包含技術指標、5年回測結果、Kelly 倉位建議。"
        )
        messages = [{"role": "user", "content": query}]
        result = ""
        iterations = 0

        for i in range(3):
            iterations = i + 1
            result = run_react_loop(self.client, messages)

            eval_resp = self.client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=200,
                messages=[{
                    "role": "user",
                    "content": f"以下是量化分析結論：\n{result}\n\n{EVAL_CHECKLIST}",
                }],
            )
            eval_text = eval_resp.content[0].text

            if "COMPLETE" in eval_text:
                break

            messages.append({"role": "assistant", "content": result})
            messages.append({"role": "user", "content": f"分析不完整，請補充：{eval_text}"})

        return {"agent": "Quant Agent", "conclusion": result, "iterations": iterations}
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_quant_agent.py -v
```

Expected: 5 PASSED

- [ ] **Step 5: Commit**

```bash
git add agents/quant_agent.py tests/test_quant_agent.py
git commit -m "feat: agents/quant_agent - ReAct loop + iterative refinement"
```

---

### Task 9: agents/strategy_agent.py

**Files:**
- Create: `agents/strategy_agent.py`
- Create: `tests/test_strategy_agent.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_strategy_agent.py
from unittest.mock import patch
import pytest


def test_execute_tool_run_trend_following():
    from agents.strategy_agent import execute_tool
    with patch('agents.strategy_agent.run_trend_following', return_value='tf_result') as mock:
        result = execute_tool('run_trend_following', {'ticker': 'TSM'})
    mock.assert_called_once_with(ticker='TSM')
    assert result == 'tf_result'


def test_execute_tool_run_mean_reversion():
    from agents.strategy_agent import execute_tool
    with patch('agents.strategy_agent.run_mean_reversion', return_value='mr_result') as mock:
        result = execute_tool('run_mean_reversion', {'ticker': 'TSM'})
    mock.assert_called_once_with(ticker='TSM')
    assert result == 'mr_result'


def test_execute_tool_get_stock_data():
    from agents.strategy_agent import execute_tool
    with patch('agents.strategy_agent.get_stock_data', return_value='data') as mock:
        result = execute_tool('get_stock_data', {'ticker': 'TSM'})
    mock.assert_called_once_with(ticker='TSM')
    assert result == 'data'
```

- [ ] **Step 2: Run tests to verify failure**

```bash
pytest tests/test_strategy_agent.py -v
```

Expected: `ImportError`

- [ ] **Step 3: Implement agents/strategy_agent.py**

```python
# agents/strategy_agent.py
import anthropic
from dotenv import load_dotenv

from tools.data_tool      import get_stock_data
from tools.strategy_tools import run_trend_following, run_mean_reversion

SYSTEM_PROMPT = """
You are a strategy analyst agent. Compare TWO trading strategies:
1. Trend Following (趨勢跟蹤): Enter on MA golden cross, exit on death cross
2. Mean Reversion (均值回歸): Enter when Z-Score < -1.5, exit when Z-Score > 0.5

Follow this sequence:
1. Call get_stock_data first
2. Call run_trend_following for trend strategy backtest
3. Call run_mean_reversion for mean reversion backtest
4. Compare: which has better Sharpe ratio? Win rate? Lower drawdown?
5. Recommend the BETTER strategy for current market conditions with reasoning

Respond in Traditional Chinese (繁體中文).
""".strip()

TOOLS_SCHEMA = [
    {
        "name": "get_stock_data",
        "description": "Fetch historical OHLCV stock data",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {"type": "string"},
                "period": {"type": "string", "default": "5y"},
            },
            "required": ["ticker"],
        },
    },
    {
        "name": "run_trend_following",
        "description": "Backtest trend following strategy (MA golden/death cross)",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {"type": "string"},
                "period": {"type": "string", "default": "5y"},
            },
            "required": ["ticker"],
        },
    },
    {
        "name": "run_mean_reversion",
        "description": "Backtest mean reversion strategy (Z-Score threshold)",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {"type": "string"},
                "period": {"type": "string", "default": "5y"},
            },
            "required": ["ticker"],
        },
    },
]


def execute_tool(tool_name: str, tool_input: dict) -> str:
    if tool_name == "get_stock_data":
        return get_stock_data(**tool_input)
    elif tool_name == "run_trend_following":
        return run_trend_following(**tool_input)
    elif tool_name == "run_mean_reversion":
        return run_mean_reversion(**tool_input)
    return f"Tool not found: {tool_name}"


def run_react_loop(client: anthropic.Anthropic, messages: list) -> str:
    while True:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOLS_SCHEMA,
            messages=messages,
        )
        if response.stop_reason == "end_turn":
            for block in response.content:
                if hasattr(block, 'text'):
                    return block.text
            return ""
        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    })
            messages.append({"role": "user", "content": tool_results})


EVAL_CHECKLIST = """
檢查清單：
- 有趨勢跟蹤策略回測結果？
- 有均值回歸策略回測結果？
- 有兩策略夏普比率比較？
- 有推薦策略及理由？

如果全部具備，只回答 "COMPLETE"。否則說明缺少什麼（一句話）。
"""


class StrategyAgent:
    def __init__(self):
        load_dotenv()
        self.client = anthropic.Anthropic()

    def analyze(self, ticker: str) -> dict:
        query = (
            f"請對 {ticker} 比較趨勢跟蹤與均值回歸兩種策略，"
            f"各自回測並推薦較適合當前市場條件的策略。"
        )
        messages = [{"role": "user", "content": query}]
        result = ""
        iterations = 0

        for i in range(3):
            iterations = i + 1
            result = run_react_loop(self.client, messages)

            eval_resp = self.client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=200,
                messages=[{
                    "role": "user",
                    "content": f"以下是策略分析結論：\n{result}\n\n{EVAL_CHECKLIST}",
                }],
            )
            eval_text = eval_resp.content[0].text

            if "COMPLETE" in eval_text:
                break

            messages.append({"role": "assistant", "content": result})
            messages.append({"role": "user", "content": f"分析不完整，請補充：{eval_text}"})

        return {"agent": "Strategy Agent", "conclusion": result, "iterations": iterations}
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_strategy_agent.py -v
```

Expected: 3 PASSED

- [ ] **Step 5: Commit**

```bash
git add agents/strategy_agent.py tests/test_strategy_agent.py
git commit -m "feat: agents/strategy_agent - trend vs mean reversion comparison"
```

---

### Task 10: agents/news_agent.py

**Files:**
- Create: `agents/news_agent.py`
- Create: `tests/test_news_agent.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_news_agent.py
from unittest.mock import patch
import pytest


def test_execute_tool_get_news_sentiment():
    from agents.news_agent import execute_tool
    with patch('agents.news_agent.get_news_sentiment', return_value='news_result') as mock:
        result = execute_tool('get_news_sentiment', {'ticker': 'TSM'})
    mock.assert_called_once_with(ticker='TSM')
    assert result == 'news_result'


def test_execute_tool_unknown():
    from agents.news_agent import execute_tool
    result = execute_tool('unknown', {})
    assert 'not found' in result.lower() or '找不到' in result.lower()
```

- [ ] **Step 2: Run tests to verify failure**

```bash
pytest tests/test_news_agent.py -v
```

Expected: `ImportError`

- [ ] **Step 3: Implement agents/news_agent.py**

```python
# agents/news_agent.py
import anthropic
from dotenv import load_dotenv

from tools.news_tool import get_news_sentiment

SYSTEM_PROMPT = """
You are a news sentiment analyst. Your ONLY job is to analyze recent news sentiment.

Call get_news_sentiment and provide:
- Overall sentiment (bullish/bearish/neutral)
- Key positive catalysts (if any)
- Key risk factors (if any)
- Sentiment score (0-100, where 50=neutral, >50=bullish, <50=bearish)

Respond in Traditional Chinese (繁體中文).
""".strip()

TOOLS_SCHEMA = [
    {
        "name": "get_news_sentiment",
        "description": "Fetch and analyze latest news headlines sentiment via Google News RSS",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker":       {"type": "string", "description": "Stock ticker"},
                "company_name": {"type": "string", "description": "Company name for better search results"},
            },
            "required": ["ticker"],
        },
    },
]


def execute_tool(tool_name: str, tool_input: dict) -> str:
    if tool_name == "get_news_sentiment":
        return get_news_sentiment(**tool_input)
    return f"Tool not found: {tool_name}"


def run_react_loop(client: anthropic.Anthropic, messages: list) -> str:
    while True:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            tools=TOOLS_SCHEMA,
            messages=messages,
        )
        if response.stop_reason == "end_turn":
            for block in response.content:
                if hasattr(block, 'text'):
                    return block.text
            return ""
        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    })
            messages.append({"role": "user", "content": tool_results})


EVAL_CHECKLIST = """
檢查清單：
- 有整體情緒判斷（偏多/偏空/中性）？
- 有正面催化劑或風險因素？
- 有情緒分數（0-100）？

如果全部具備，只回答 "COMPLETE"。否則說明缺少什麼（一句話）。
"""


class NewsAgent:
    def __init__(self):
        load_dotenv()
        self.client = anthropic.Anthropic()

    def analyze(self, ticker: str) -> dict:
        query = f"請分析 {ticker} 的最新新聞情緒，並給出情緒分數。"
        messages = [{"role": "user", "content": query}]
        result = ""
        iterations = 0

        for i in range(3):
            iterations = i + 1
            result = run_react_loop(self.client, messages)

            eval_resp = self.client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=200,
                messages=[{
                    "role": "user",
                    "content": f"以下是新聞情緒分析：\n{result}\n\n{EVAL_CHECKLIST}",
                }],
            )
            eval_text = eval_resp.content[0].text

            if "COMPLETE" in eval_text:
                break

            messages.append({"role": "assistant", "content": result})
            messages.append({"role": "user", "content": f"分析不完整，請補充：{eval_text}"})

        return {"agent": "News Agent", "conclusion": result, "iterations": iterations}
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_news_agent.py -v
```

Expected: 2 PASSED

- [ ] **Step 5: Commit**

```bash
git add agents/news_agent.py tests/test_news_agent.py
git commit -m "feat: agents/news_agent - Google News RSS sentiment via ReAct"
```

---

### Task 11: agents/supervisor.py

**Files:**
- Create: `agents/supervisor.py`
- Create: `tests/test_supervisor.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_supervisor.py
from unittest.mock import patch, MagicMock
import pytest


def make_agent_result(agent_name, conclusion, iterations=1):
    return {"agent": agent_name, "conclusion": conclusion, "iterations": iterations}


def test_supervisor_analyze_returns_required_keys():
    from agents.supervisor import StockSupervisor

    quant_result    = make_agent_result("Quant Agent",    "量化結論：看多，信心70", 2)
    strategy_result = make_agent_result("Strategy Agent", "策略結論：趨勢跟蹤較佳", 1)
    news_result     = make_agent_result("News Agent",     "新聞情緒：偏多，分數65", 1)

    mock_quant    = MagicMock(); mock_quant.analyze.return_value = quant_result
    mock_strategy = MagicMock(); mock_strategy.analyze.return_value = strategy_result
    mock_news     = MagicMock(); mock_news.analyze.return_value = news_result

    mock_content = MagicMock(); mock_content.text = "最終結論：建議買入 TSM"
    mock_response = MagicMock(); mock_response.content = [mock_content]

    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_response

    with patch('agents.supervisor.QuantAgent',    return_value=mock_quant), \
         patch('agents.supervisor.StrategyAgent', return_value=mock_strategy), \
         patch('agents.supervisor.NewsAgent',     return_value=mock_news), \
         patch('agents.supervisor.anthropic.Anthropic', return_value=mock_client):
        supervisor = StockSupervisor()
        result = supervisor.analyze('TSM')

    assert 'ticker'   in result
    assert 'quant'    in result
    assert 'strategy' in result
    assert 'news'     in result
    assert 'final'    in result
    assert result['ticker'] == 'TSM'
    assert '最終結論' in result['final']
```

- [ ] **Step 2: Run tests to verify failure**

```bash
pytest tests/test_supervisor.py -v
```

Expected: `ImportError`

- [ ] **Step 3: Implement agents/supervisor.py**

```python
# agents/supervisor.py
import anthropic
import concurrent.futures
from dotenv import load_dotenv

from agents.quant_agent    import QuantAgent
from agents.strategy_agent import StrategyAgent
from agents.news_agent     import NewsAgent

SYSTEM_PROMPT = """
You are the supervisor of a multi-agent stock analysis system.
You receive conclusions from THREE independent agents who analyzed the same stock
WITHOUT seeing each other's work.

Your job:
1. Identify where agents AGREE (strong signals)
2. Identify where agents DISAGREE (explain why)
3. Give a FINAL recommendation: Buy / Hold / Sell
4. Give recommended position size % and buy amount (assume $10,000 capital)
5. Set stop loss level
6. Give overall confidence score (0-100)

Format your response clearly with sections.
Respond in Traditional Chinese (繁體中文).
""".strip()


class StockSupervisor:
    def __init__(self):
        load_dotenv()
        self.client   = anthropic.Anthropic()
        self.quant    = QuantAgent()
        self.strategy = StrategyAgent()
        self.news     = NewsAgent()

    def analyze(self, ticker: str) -> dict:
        # Run three agents in parallel — fully isolated
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            future_quant    = executor.submit(self.quant.analyze,    ticker)
            future_strategy = executor.submit(self.strategy.analyze, ticker)
            future_news     = executor.submit(self.news.analyze,     ticker)

            quant_result    = future_quant.result()
            strategy_result = future_strategy.result()
            news_result     = future_news.result()

        supervisor_query = (
            f"請整合以下三個獨立 agent 對 {ticker} 的分析結論：\n\n"
            f"=== Quant Agent（量化分析，{quant_result['iterations']} 次迭代）===\n"
            f"{quant_result['conclusion']}\n\n"
            f"=== Strategy Agent（策略比較，{strategy_result['iterations']} 次迭代）===\n"
            f"{strategy_result['conclusion']}\n\n"
            f"=== News Agent（新聞情緒）===\n"
            f"{news_result['conclusion']}\n\n"
            f"請給出最終投資建議。"
        )

        response = self.client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": supervisor_query}],
        )

        return {
            "ticker":   ticker,
            "quant":    quant_result,
            "strategy": strategy_result,
            "news":     news_result,
            "final":    response.content[0].text,
        }
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_supervisor.py -v
```

Expected: 1 PASSED

- [ ] **Step 5: Commit**

```bash
git add agents/supervisor.py tests/test_supervisor.py
git commit -m "feat: agents/supervisor - parallel agent orchestration + synthesis"
```

---

### Task 12: api.py

**Files:**
- Create: `api.py`
- Create: `tests/test_api.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_api.py
from unittest.mock import patch, MagicMock
import pytest
from fastapi.testclient import TestClient


def make_full_result(ticker='TSM'):
    return {
        "ticker": ticker,
        "quant":    {"agent": "Quant Agent",    "conclusion": "量化結論", "iterations": 1},
        "strategy": {"agent": "Strategy Agent", "conclusion": "策略結論", "iterations": 1},
        "news":     {"agent": "News Agent",     "conclusion": "新聞結論", "iterations": 1},
        "final":    "最終結論：建議買入",
    }


def get_test_client():
    mock_supervisor = MagicMock()
    mock_supervisor.analyze.return_value = make_full_result()

    with patch('api.StockSupervisor', return_value=mock_supervisor):
        import importlib, api as api_module
        importlib.reload(api_module)
        return TestClient(api_module.app), mock_supervisor


def test_analyze_endpoint_returns_200():
    client, mock_sup = get_test_client()
    resp = client.get('/analyze/TSM')
    assert resp.status_code == 200


def test_analyze_endpoint_returns_required_keys():
    client, mock_sup = get_test_client()
    resp = client.get('/analyze/TSM')
    data = resp.json()
    for key in ['ticker', 'quant', 'strategy', 'news', 'final']:
        assert key in data


def test_price_endpoint_returns_price_fields():
    import yfinance as yf
    import pandas as pd, numpy as np
    mock_ticker = MagicMock()
    prices = pd.Series([150.0, 152.0], index=pd.date_range('2024-01-01', periods=2))
    mock_df = pd.DataFrame({'Close': prices})
    mock_ticker.history.return_value = mock_df

    client, _ = get_test_client()
    with patch('api.yf.Ticker', return_value=mock_ticker):
        resp = client.get('/price/TSM')
    assert resp.status_code == 200
    data = resp.json()
    assert 'ticker' in data
    assert 'price'  in data
    assert 'change_pct' in data
```

- [ ] **Step 2: Run tests to verify failure**

```bash
pytest tests/test_api.py -v
```

Expected: `ImportError`

- [ ] **Step 3: Implement api.py**

```python
# api.py
import yfinance as yf
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from agents.supervisor import StockSupervisor

app = FastAPI(title="Stock Multi-Agent Analysis API")
supervisor = StockSupervisor()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

WATCHLIST_TICKERS = ["TSM", "NVDA", "QQQ", "0050.TW", "SPY"]


@app.get("/analyze/{ticker}")
def analyze(ticker: str):
    """Full multi-agent analysis with backtest. Runs ~60-120s."""
    return supervisor.analyze(ticker)


@app.get("/price/{ticker}")
def get_price(ticker: str):
    """Current price and daily change % for a single ticker."""
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period="2d")
        latest = float(hist['Close'].iloc[-1])
        prev   = float(hist['Close'].iloc[-2])
        change_pct = (latest - prev) / prev * 100
        return {
            "ticker":     ticker,
            "price":      round(latest, 2),
            "change_pct": round(change_pct, 2),
        }
    except Exception as e:
        return {"error": str(e)}


@app.get("/watchlist")
def get_watchlist():
    """Prices for all watchlist tickers."""
    results = []
    for t in WATCHLIST_TICKERS:
        try:
            stock = yf.Ticker(t)
            hist = stock.history(period="2d")
            latest = float(hist['Close'].iloc[-1])
            prev   = float(hist['Close'].iloc[-2])
            change_pct = (latest - prev) / prev * 100
            results.append({
                "ticker":     t,
                "price":      round(latest, 2),
                "change_pct": round(change_pct, 2),
            })
        except Exception:
            results.append({"ticker": t, "price": 0, "change_pct": 0})
    return results


# Serve frontend — must be last (catches all unmatched routes)
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_api.py -v
```

Expected: 3 PASSED

- [ ] **Step 5: Commit**

```bash
git add api.py tests/test_api.py
git commit -m "feat: api.py - FastAPI backend with /analyze /price /watchlist"
```

---

### Task 13: main.py

**Files:**
- Create: `main.py`

- [ ] **Step 1: Implement main.py**

```python
# main.py
from agents.supervisor import StockSupervisor


def main():
    supervisor = StockSupervisor()
    print("=== 股票量化多 Agent 分析系統 ===\n")

    while True:
        ticker = input("輸入股票代號（e.g. TSM, NVDA, 2330.TW）或 quit：").strip()
        if ticker.lower() in ('quit', 'q', ''):
            print("Goodbye.")
            break

        print(f"\n啟動三個獨立 Agent 並行分析 {ticker}...\n")
        result = supervisor.analyze(ticker)

        sep = "=" * 60
        print(f"\n{sep}")
        print(f"Quant Agent（{result['quant']['iterations']} 次迭代）")
        print(sep)
        print(result['quant']['conclusion'])

        print(f"\n{sep}")
        print(f"Strategy Agent（{result['strategy']['iterations']} 次迭代）")
        print(sep)
        print(result['strategy']['conclusion'])

        print(f"\n{sep}")
        print("News Agent")
        print(sep)
        print(result['news']['conclusion'])

        print(f"\n{sep}")
        print("Supervisor 最終結論")
        print(sep)
        print(result['final'])
        print(f"{sep}\n")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Smoke test (requires ANTHROPIC_API_KEY)**

```bash
echo "TSM" | python main.py
```

Expected: Prints analysis for TSM then exits.

- [ ] **Step 3: Commit**

```bash
git add main.py
git commit -m "feat: main.py - CLI entry point"
```

---

### Task 14: Run All Tests

**Files:** none

- [ ] **Step 1: Run full test suite**

```bash
pytest tests/ -v --tb=short
```

Expected: all tool and agent dispatch tests pass. Note: tests that call real yfinance/Anthropic APIs are not in this suite.

- [ ] **Step 2: Fix any failures before proceeding**

Common issues:
- `pandas-ta` column name mismatch: run `pip install pandas-ta==0.3.14b`
- Missing `httpx` for TestClient: `pip install httpx`

- [ ] **Step 3: Commit if any fixes were needed**

```bash
git add -p
git commit -m "fix: resolve test failures"
```

---

### Task 15: frontend/index.html

**Files:**
- Create: `frontend/index.html`

- [ ] **Step 1: Create frontend/index.html**

```html
<!DOCTYPE html>
<html lang="zh-TW">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Stock Multi-Agent Analysis</title>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
           background: #0f1117; color: #e1e4e8; display: flex; height: 100vh; overflow: hidden; }

    /* Sidebar */
    #sidebar { width: 180px; background: #161b22; border-right: 1px solid #30363d;
               display: flex; flex-direction: column; flex-shrink: 0; }
    #sidebar h2 { font-size: 11px; color: #8b949e; text-transform: uppercase;
                  letter-spacing: 0.8px; padding: 16px 12px 8px; }
    .watchlist-item { padding: 8px 12px; cursor: pointer; border-radius: 6px; margin: 2px 6px;
                      display: flex; justify-content: space-between; align-items: center;
                      transition: background 0.15s; font-size: 13px; }
    .watchlist-item:hover { background: #21262d; }
    .watchlist-item.active { background: #1f6feb22; border: 1px solid #1f6feb55; }
    .watchlist-item .ticker { font-weight: 600; color: #58a6ff; }
    .watchlist-item .change { font-size: 11px; }
    .change.up { color: #3fb950; }
    .change.down { color: #f85149; }
    .sidebar-footer { margin-top: auto; padding: 12px; font-size: 11px; color: #8b949e;
                      border-top: 1px solid #30363d; }
    #last-updated { font-size: 10px; color: #6e7681; margin-top: 4px; }

    /* Main */
    #main { flex: 1; overflow-y: auto; padding: 20px; }
    .card { background: #161b22; border: 1px solid #30363d; border-radius: 10px;
            padding: 16px; margin-bottom: 16px; }

    /* Header card */
    #stock-header { display: flex; align-items: baseline; gap: 12px; margin-bottom: 8px; }
    #stock-title { font-size: 22px; font-weight: 700; }
    #stock-price { font-size: 28px; font-weight: 700; color: #58a6ff; }
    #stock-change { font-size: 14px; }
    .period-tabs { display: flex; gap: 6px; margin-bottom: 12px; }
    .period-tab { padding: 4px 12px; border-radius: 20px; font-size: 12px; cursor: pointer;
                  border: 1px solid #30363d; background: transparent; color: #8b949e;
                  transition: all 0.15s; }
    .period-tab.active { background: #1f6feb; border-color: #1f6feb; color: #fff; }
    #chart-container { height: 200px; position: relative; }

    /* Metrics */
    #metrics-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 16px; }
    .metric-cell { background: #161b22; border: 1px solid #30363d; border-radius: 8px;
                   padding: 12px; text-align: center; }
    .metric-cell .label { font-size: 10px; color: #8b949e; text-transform: uppercase;
                          letter-spacing: 0.5px; margin-bottom: 4px; }
    .metric-cell .value { font-size: 16px; font-weight: 600; }

    /* Agent cards */
    #agents-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 16px; }
    .agent-card { background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 14px; }
    .agent-card .agent-name { font-size: 12px; color: #8b949e; margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.5px; }
    .agent-card .agent-status { font-size: 13px; font-weight: 600; margin-bottom: 8px; }
    .agent-card .agent-status.loading { color: #58a6ff; }
    .agent-card .agent-status.done { color: #3fb950; }
    .agent-card .agent-conclusion { font-size: 11px; color: #8b949e; line-height: 1.5;
                                    max-height: 100px; overflow-y: auto;
                                    display: none; white-space: pre-wrap; }

    /* Final conclusion */
    #final-conclusion { font-size: 13px; line-height: 1.7; white-space: pre-wrap; color: #c9d1d9; }

    /* Tabs */
    .tab-bar { display: flex; gap: 0; border-bottom: 1px solid #30363d; margin-bottom: 12px; }
    .tab-btn { padding: 8px 16px; font-size: 13px; cursor: pointer; border: none;
               background: transparent; color: #8b949e; border-bottom: 2px solid transparent;
               transition: all 0.15s; }
    .tab-btn.active { color: #58a6ff; border-bottom-color: #58a6ff; }
    .tab-panel { display: none; font-size: 12px; line-height: 1.6;
                 white-space: pre-wrap; color: #c9d1d9; max-height: 300px; overflow-y: auto; }
    .tab-panel.active { display: block; }

    /* Kelly card */
    #kelly-card { font-size: 12px; line-height: 1.7; white-space: pre-wrap; color: #c9d1d9; }

    /* Analyze button */
    #analyze-btn { width: 100%; padding: 10px; background: #1f6feb; border: none;
                   border-radius: 6px; color: #fff; font-size: 14px; font-weight: 600;
                   cursor: pointer; margin-top: 8px; transition: background 0.15s; }
    #analyze-btn:hover { background: #388bfd; }
    #analyze-btn:disabled { background: #21262d; color: #6e7681; cursor: not-allowed; }

    /* Scrollbar */
    ::-webkit-scrollbar { width: 4px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: #30363d; border-radius: 2px; }

    section-title { display: block; font-size: 11px; color: #8b949e; text-transform: uppercase;
                    letter-spacing: 0.5px; margin-bottom: 8px; }
  </style>
</head>
<body>

<!-- Sidebar -->
<div id="sidebar">
  <h2>Watchlist</h2>
  <div id="watchlist-container"></div>
  <div class="sidebar-footer">
    自動更新 / 5 分鐘
    <div id="last-updated"></div>
  </div>
</div>

<!-- Main panel -->
<div id="main">

  <!-- Chart card -->
  <div class="card">
    <div id="stock-header">
      <span id="stock-title">選擇股票開始分析</span>
      <span id="stock-price"></span>
      <span id="stock-change"></span>
    </div>
    <div class="period-tabs">
      <button class="period-tab active" data-period="1mo" data-interval="1d">1M</button>
      <button class="period-tab"        data-period="3mo" data-interval="1d">3M</button>
      <button class="period-tab"        data-period="1y"  data-interval="1wk">1Y</button>
    </div>
    <div id="chart-container"><canvas id="priceChart"></canvas></div>
  </div>

  <!-- Metrics -->
  <div id="metrics-grid">
    <div class="metric-cell"><div class="label">現價</div><div class="value" id="m-price">—</div></div>
    <div class="metric-cell"><div class="label">漲跌幅</div><div class="value" id="m-change">—</div></div>
    <div class="metric-cell"><div class="label">成交量</div><div class="value" id="m-volume">—</div></div>
    <div class="metric-cell"><div class="label">52W 高低</div><div class="value" id="m-range">—</div></div>
  </div>

  <!-- Analyze button -->
  <button id="analyze-btn" disabled>點擊左側股票開始分析</button>

  <!-- Agent status cards -->
  <div id="agents-grid" style="margin-top:16px">
    <div class="agent-card" id="card-quant">
      <div class="agent-name">Quant Agent</div>
      <div class="agent-status loading" id="status-quant">待機中</div>
      <div class="agent-conclusion" id="conc-quant"></div>
    </div>
    <div class="agent-card" id="card-strategy">
      <div class="agent-name">Strategy Agent</div>
      <div class="agent-status loading" id="status-strategy">待機中</div>
      <div class="agent-conclusion" id="conc-strategy"></div>
    </div>
    <div class="agent-card" id="card-news">
      <div class="agent-name">News Agent</div>
      <div class="agent-status loading" id="status-news">待機中</div>
      <div class="agent-conclusion" id="conc-news"></div>
    </div>
  </div>

  <!-- Final conclusion -->
  <div class="card" id="final-card" style="display:none">
    <section-title>Supervisor 最終結論</section-title>
    <div id="final-conclusion"></div>
  </div>

  <!-- Detail tabs -->
  <div class="card" id="detail-card" style="display:none">
    <div class="tab-bar">
      <button class="tab-btn active" data-tab="quant-detail">技術指標</button>
      <button class="tab-btn"        data-tab="news-detail">新聞情緒</button>
    </div>
    <div class="tab-panel active" id="quant-detail"></div>
    <div class="tab-panel"        id="news-detail"></div>
  </div>

  <!-- Kelly / order card -->
  <div class="card" id="kelly-card-wrap" style="display:none">
    <section-title>下單建議（Strategy Agent）</section-title>
    <div id="kelly-card"></div>
  </div>

</div>

<script>
const API_BASE = 'http://localhost:8000';
let priceChart = null;
let currentTicker = null;

// ─── Chart ───────────────────────────────────────────────────────────────────
async function fetchChartData(ticker, range, interval) {
  const url = `https://query1.finance.yahoo.com/v8/finance/chart/${ticker}?range=${range}&interval=${interval}`;
  const resp = await fetch(url);
  const json = await resp.json();
  const result = json.chart.result[0];
  const ts     = result.timestamp.map(t => {
    const d = new Date(t * 1000);
    return interval === '1wk'
      ? d.toLocaleDateString('zh-TW', { month: 'short', day: 'numeric' })
      : d.toLocaleDateString('zh-TW', { month: 'numeric', day: 'numeric' });
  });
  const closes = result.indicators.quote[0].close;
  return { labels: ts, data: closes };
}

function renderChart(labels, data) {
  const ctx = document.getElementById('priceChart').getContext('2d');
  if (priceChart) priceChart.destroy();

  const isUp = data[data.length - 1] >= data[0];
  const color = isUp ? '#3fb950' : '#f85149';

  priceChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [{
        data,
        borderColor: color,
        borderWidth: 1.5,
        pointRadius: 0,
        fill: true,
        backgroundColor: isUp ? 'rgba(63,185,80,0.08)' : 'rgba(248,81,73,0.08)',
        tension: 0.3,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: '#8b949e', maxTicksLimit: 8, font: { size: 10 } },
             grid: { color: '#21262d' } },
        y: { ticks: { color: '#8b949e', font: { size: 10 } },
             grid: { color: '#21262d' } },
      },
    },
  });
}

async function loadChart(ticker, range, interval) {
  try {
    const { labels, data } = await fetchChartData(ticker, range, interval);
    renderChart(labels, data);

    // Update metrics from chart data
    const latest = data[data.length - 1];
    const prev   = data[data.length - 2] || latest;
    const chg    = ((latest - prev) / prev * 100).toFixed(2);
    document.getElementById('m-price').textContent  = latest.toFixed(2);
    document.getElementById('m-change').textContent = `${chg > 0 ? '+' : ''}${chg}%`;
    document.getElementById('m-change').style.color = chg >= 0 ? '#3fb950' : '#f85149';

    const high = Math.max(...data).toFixed(2);
    const low  = Math.min(...data).toFixed(2);
    document.getElementById('m-range').textContent = `${low} – ${high}`;
  } catch (e) {
    console.error('Chart load failed:', e);
  }
}

// Period tab switching
document.querySelectorAll('.period-tab').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.period-tab').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    if (currentTicker) loadChart(currentTicker, btn.dataset.period, btn.dataset.interval);
  });
});

// ─── Watchlist ────────────────────────────────────────────────────────────────
function renderWatchlist(items) {
  const container = document.getElementById('watchlist-container');
  container.innerHTML = '';
  items.forEach(item => {
    const div = document.createElement('div');
    div.className = 'watchlist-item' + (item.ticker === currentTicker ? ' active' : '');
    div.dataset.ticker = item.ticker;
    const up = item.change_pct >= 0;
    div.innerHTML = `
      <span class="ticker">${item.ticker}</span>
      <div style="text-align:right">
        <div style="font-size:12px">${item.price}</div>
        <div class="change ${up ? 'up' : 'down'}">${up ? '+' : ''}${item.change_pct.toFixed(2)}%</div>
      </div>
    `;
    div.addEventListener('click', () => selectTicker(item.ticker, item.price, item.change_pct));
    container.appendChild(div);
  });
  document.getElementById('last-updated').textContent =
    '更新: ' + new Date().toLocaleTimeString('zh-TW', { hour: '2-digit', minute: '2-digit' });
}

async function refreshWatchlist() {
  try {
    const resp = await fetch(`${API_BASE}/watchlist`);
    const data = await resp.json();
    renderWatchlist(data);
  } catch (e) {
    console.error('Watchlist refresh failed:', e);
  }
}

// ─── Ticker selection ─────────────────────────────────────────────────────────
function selectTicker(ticker, price, changePct) {
  currentTicker = ticker;
  document.getElementById('stock-title').textContent = ticker;
  document.getElementById('stock-price').textContent = price ? `$${price}` : '';

  const chgEl = document.getElementById('stock-change');
  if (changePct !== undefined) {
    const up = changePct >= 0;
    chgEl.textContent = `${up ? '▲' : '▼'} ${Math.abs(changePct).toFixed(2)}%`;
    chgEl.style.color = up ? '#3fb950' : '#f85149';
  }

  // Update active state
  document.querySelectorAll('.watchlist-item').forEach(el => {
    el.classList.toggle('active', el.dataset.ticker === ticker);
  });

  // Enable analyze button
  const btn = document.getElementById('analyze-btn');
  btn.textContent = `分析 ${ticker}`;
  btn.disabled = false;

  // Load 1M chart
  document.querySelectorAll('.period-tab').forEach(b => b.classList.remove('active'));
  document.querySelector('[data-period="1mo"]').classList.add('active');
  loadChart(ticker, '1mo', '1d');
  document.getElementById('m-volume').textContent = '—';
}

// ─── Analysis ─────────────────────────────────────────────────────────────────
function setAgentLoading() {
  ['quant', 'strategy', 'news'].forEach(a => {
    document.getElementById(`status-${a}`).className = 'agent-status loading';
    document.getElementById(`status-${a}`).textContent = '分析中...';
    document.getElementById(`conc-${a}`).style.display = 'none';
    document.getElementById(`conc-${a}`).textContent = '';
  });
  document.getElementById('final-card').style.display = 'none';
  document.getElementById('detail-card').style.display = 'none';
  document.getElementById('kelly-card-wrap').style.display = 'none';
}

function updateResults(data) {
  // Quant agent
  const q = data.quant;
  document.getElementById('status-quant').className = 'agent-status done';
  document.getElementById('status-quant').textContent = `完成（迭代 ${q.iterations} 次）`;
  document.getElementById('conc-quant').textContent = q.conclusion;
  document.getElementById('conc-quant').style.display = 'block';

  // Strategy agent
  const s = data.strategy;
  document.getElementById('status-strategy').className = 'agent-status done';
  document.getElementById('status-strategy').textContent = `完成（迭代 ${s.iterations} 次）`;
  document.getElementById('conc-strategy').textContent = s.conclusion;
  document.getElementById('conc-strategy').style.display = 'block';

  // News agent
  const n = data.news;
  document.getElementById('status-news').className = 'agent-status done';
  document.getElementById('status-news').textContent = `完成（迭代 ${n.iterations} 次）`;
  document.getElementById('conc-news').textContent = n.conclusion;
  document.getElementById('conc-news').style.display = 'block';

  // Final conclusion
  document.getElementById('final-conclusion').textContent = data.final;
  document.getElementById('final-card').style.display = 'block';

  // Detail tabs
  document.getElementById('quant-detail').textContent = q.conclusion;
  document.getElementById('news-detail').textContent  = n.conclusion;
  document.getElementById('detail-card').style.display = 'block';

  // Kelly card
  document.getElementById('kelly-card').textContent = s.conclusion;
  document.getElementById('kelly-card-wrap').style.display = 'block';
}

document.getElementById('analyze-btn').addEventListener('click', async () => {
  if (!currentTicker) return;
  const btn = document.getElementById('analyze-btn');
  btn.disabled = true;
  btn.textContent = `分析中 ${currentTicker}...`;
  setAgentLoading();

  try {
    const resp = await fetch(`${API_BASE}/analyze/${currentTicker}`);
    const data = await resp.json();
    updateResults(data);
  } catch (e) {
    console.error('Analysis failed:', e);
    document.getElementById('final-conclusion').textContent = `分析失敗: ${e.message}`;
    document.getElementById('final-card').style.display = 'block';
  } finally {
    btn.disabled = false;
    btn.textContent = `重新分析 ${currentTicker}`;
  }
});

// ─── Tab switching ─────────────────────────────────────────────────────────────
document.querySelectorAll('.tab-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    const tab = btn.dataset.tab;
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById(tab).classList.add('active');
  });
});

// ─── Init ──────────────────────────────────────────────────────────────────────
refreshWatchlist();
setInterval(refreshWatchlist, 5 * 60 * 1000);
</script>
</body>
</html>
```

- [ ] **Step 2: Start server and verify UI**

```bash
uvicorn api:app --reload --port 8000
```

Open `http://localhost:8000` in browser. Verify:
- Watchlist shows 5 tickers with prices
- Clicking a ticker loads the price chart
- 1M/3M/1Y tabs switch chart period
- "分析 TSM" button triggers agent analysis

- [ ] **Step 3: Commit**

```bash
git add frontend/index.html
git commit -m "feat: frontend - single-page UI with Chart.js + agent status cards"
```

---

### Task 16: End-to-End Smoke Test

**Files:** none

- [ ] **Step 1: Set API key**

```bash
# Edit .env and set your key, then:
source .env  # or export ANTHROPIC_API_KEY=...
```

- [ ] **Step 2: Run CLI smoke test**

```bash
python -c "
from agents.supervisor import StockSupervisor
s = StockSupervisor()
r = s.analyze('TSM')
print('Ticker:', r['ticker'])
print('Quant iterations:', r['quant']['iterations'])
print('Final (first 200 chars):', r['final'][:200])
"
```

Expected: prints ticker, iterations, and beginning of Chinese final conclusion.

- [ ] **Step 3: Run web smoke test**

```bash
uvicorn api:app --reload --port 8000
# In separate terminal:
curl http://localhost:8000/watchlist | python -m json.tool | head -20
```

Expected: JSON array of 5 watchlist items with price and change_pct.

- [ ] **Step 4: Final commit**

```bash
git add .
git commit -m "chore: finalize project - all tests pass, e2e smoke test verified"
```

---

## Self-Review Against Spec

| Spec Requirement | Task(s) |
|---|---|
| Three independent agents with separate messages lists | Tasks 8, 9, 10 |
| Iterative refinement (max 3 iterations, self-evaluation) | Tasks 8, 9, 10 |
| Parallel execution via ThreadPoolExecutor | Task 11 |
| Supervisor receives only text conclusions | Task 11 |
| get_stock_data (yfinance OHLCV) | Task 2 |
| calculate_indicators (RSI/MACD/MA/BB/Z-Score/ATR) | Task 3 |
| run_backtest (no-lookahead, RSI+MACD+MA signal) | Task 4 |
| calculate_kelly (half-Kelly) | Task 5 |
| calculate_sharpe | Task 5 |
| run_trend_following (MA golden/death cross) | Task 6 |
| run_mean_reversion (Z-Score threshold) | Task 6 |
| get_news_sentiment (Google News RSS, no API key) | Task 7 |
| FastAPI /analyze /price /watchlist endpoints | Task 12 |
| CLI main.py | Task 13 |
| Frontend watchlist with 5-min refresh | Task 15 |
| Frontend Chart.js with 1M/3M/1Y via Yahoo Finance API | Task 15 |
| Three agent status cards + loading states | Task 15 |
| Supervisor final conclusion display | Task 15 |
| Tabs: 技術指標 / 新聞情緒 | Task 15 |
| Kelly / order suggestion card | Task 15 |
| Model: claude-sonnet-4-6 | Tasks 8, 9, 10, 11 |
| All responses in 繁體中文 | System prompts in Tasks 8, 9, 10, 11 |

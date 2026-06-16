# ETF 追蹤儀表板 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 新增獨立頁面 `/etf/dashboard`，顯示自選 ETF 的即時追蹤儀表板，含 KPI 卡片、詳細表格、近 5 日折線圖 + 成交量長條圖，每 30 秒自動刷新。

**Architecture:** `tools/dashboard_tool.py` 封裝所有資料邏輯（市場狀態判斷 + 資料聚合），`api.py` 新增兩個 endpoint 薄薄包一層，`frontend/etf-dashboard.html` 純前端頁面呼叫 `/etf/dashboard/data`。

**Tech Stack:** Python 3.11, FastAPI, yfinance, pytest, Chart.js (CDN), Vanilla JS

---

## File Map

| 動作 | 檔案 | 說明 |
|------|------|------|
| 新建 | `tools/dashboard_tool.py` | `get_market_status()` + `get_dashboard_data()` |
| 新建 | `tests/test_dashboard_tool.py` | dashboard_tool 單元測試（12 個） |
| 新建 | `tests/test_dashboard_api.py` | endpoint 整合測試（6 個） |
| 修改 | `api.py` | 新增 `GET /etf/dashboard` 和 `GET /etf/dashboard/data` |
| 新建 | `frontend/etf-dashboard.html` | 完整儀表板頁面 |
| 修改 | `frontend/etf.html` | header 新增「儀表板 →」連結 |

---

### Task 1: `tools/dashboard_tool.py` — 市場狀態 + 資料聚合

**Files:**
- Create: `tools/dashboard_tool.py`
- Test: `tests/test_dashboard_tool.py`

- [ ] **Step 1: 寫失敗測試**

建立 `tests/test_dashboard_tool.py`：

```python
# tests/test_dashboard_tool.py
import pytest
import pandas as pd
from datetime import date
from unittest.mock import patch, MagicMock


# ── helpers ──────────────────────────────────────────────────────────────────

def _make_hist(n=10, start=100.0):
    """建立 n 筆假歷史資料（交易日頻率）。"""
    dates = pd.date_range("2026-06-02", periods=n, freq="B")
    close  = [start + i * 0.5 for i in range(n)]
    high   = [p * 1.005 for p in close]
    low    = [p * 0.995 for p in close]
    volume = [30_000_000 + i * 1_000_000 for i in range(n)]
    return pd.DataFrame(
        {"Close": close, "High": high, "Low": low, "Volume": volume},
        index=dates,
    )


# ── get_market_status ─────────────────────────────────────────────────────────

def test_market_status_returns_dict_keys():
    from tools.dashboard_tool import get_market_status
    fake = _make_hist(5)
    mock_t = MagicMock()
    mock_t.history.return_value = fake
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t):
        result = get_market_status()
    assert "status" in result
    assert "last_trade_date" in result


def test_market_status_live_when_today():
    from tools.dashboard_tool import get_market_status
    # 假設最後一筆是今天
    today = date.today()
    dates = pd.date_range(end=today, periods=5, freq="B")
    fake = pd.DataFrame(
        {"Close": [100.0] * 5, "High": [101.0] * 5,
         "Low": [99.0] * 5, "Volume": [1_000_000] * 5},
        index=dates,
    )
    mock_t = MagicMock()
    mock_t.history.return_value = fake
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t):
        result = get_market_status()
    assert result["status"] == "即時"


def test_market_status_prev_when_not_today():
    from tools.dashboard_tool import get_market_status
    fake = _make_hist(5)   # 日期落在 2026-06-02~2026-06-13，不等於今天
    mock_t = MagicMock()
    mock_t.history.return_value = fake
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t):
        result = get_market_status()
    assert result["status"] == "上一交易日"


def test_market_status_closed_on_empty():
    from tools.dashboard_tool import get_market_status
    mock_t = MagicMock()
    mock_t.history.return_value = pd.DataFrame()
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t):
        result = get_market_status()
    assert result["status"] == "休市"
    assert result["last_trade_date"] == ""


def test_market_status_closed_on_exception():
    from tools.dashboard_tool import get_market_status
    mock_t = MagicMock()
    mock_t.history.side_effect = Exception("network error")
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t):
        result = get_market_status()
    assert result["status"] == "休市"


# ── get_dashboard_data ────────────────────────────────────────────────────────

FAKE_STATUS = {"status": "上一交易日", "last_trade_date": "2026-06-13"}


def test_dashboard_data_empty_tickers():
    from tools.dashboard_tool import get_dashboard_data
    result = get_dashboard_data([], {})
    assert result["summary"]["count"] == 0
    assert result["items"] == []
    assert result["history"]["series"] == []


def test_dashboard_data_required_keys():
    from tools.dashboard_tool import get_dashboard_data
    fake = _make_hist(10)
    mock_t = MagicMock()
    mock_t.history.return_value = fake
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t), \
         patch("tools.dashboard_tool.get_market_status", return_value=FAKE_STATUS):
        result = get_dashboard_data(["0050.TW"], {"0050.TW": "元大台灣50"})
    for key in ["date", "market_status", "last_trade_date", "summary", "items", "history"]:
        assert key in result, f"missing top-level key: {key}"


def test_dashboard_data_item_keys():
    from tools.dashboard_tool import get_dashboard_data
    fake = _make_hist(10)
    mock_t = MagicMock()
    mock_t.history.return_value = fake
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t), \
         patch("tools.dashboard_tool.get_market_status", return_value=FAKE_STATUS):
        result = get_dashboard_data(["0050.TW"], {"0050.TW": "元大台灣50"})
    item = result["items"][0]
    for key in ["ticker", "name", "status", "price", "change", "change_pct", "volume", "data_date"]:
        assert key in item, f"missing item key: {key}"


def test_dashboard_data_summary_counts():
    from tools.dashboard_tool import get_dashboard_data
    fake = _make_hist(10)
    mock_t = MagicMock()
    mock_t.history.return_value = fake
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t), \
         patch("tools.dashboard_tool.get_market_status", return_value=FAKE_STATUS):
        # 單 ticker，close 持續上漲 → change_pct > 0
        result = get_dashboard_data(["0050.TW"], {"0050.TW": "元大台灣50"})
    assert result["summary"]["count"] == 1
    assert result["summary"]["up"] == 1
    assert result["summary"]["down"] == 0


def test_dashboard_data_history_five_dates():
    from tools.dashboard_tool import get_dashboard_data
    fake = _make_hist(10)
    mock_t = MagicMock()
    mock_t.history.return_value = fake
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t), \
         patch("tools.dashboard_tool.get_market_status", return_value=FAKE_STATUS):
        result = get_dashboard_data(["0050.TW"], {"0050.TW": "元大台灣50"})
    assert len(result["history"]["dates"]) == 5
    assert len(result["history"]["series"][0]["values"]) == 5


def test_dashboard_data_failed_ticker_returns_nulls():
    from tools.dashboard_tool import get_dashboard_data
    mock_t = MagicMock()
    mock_t.history.side_effect = Exception("fail")
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t), \
         patch("tools.dashboard_tool.get_market_status", return_value=FAKE_STATUS):
        result = get_dashboard_data(["BAD.TW"], {})
    item = result["items"][0]
    assert item["price"] is None
    assert item["change"] is None
    # 失敗 ticker 不中斷，count 仍為 1
    assert result["summary"]["count"] == 1
```

- [ ] **Step 2: 確認測試失敗**

```bash
cd /Users/wutingkai/Desktop/ML/Stock
pytest tests/test_dashboard_tool.py -v 2>&1 | head -20
```

Expected: `ModuleNotFoundError: No module named 'tools.dashboard_tool'`

- [ ] **Step 3: 實作 `tools/dashboard_tool.py`**

```python
# tools/dashboard_tool.py
from datetime import date

import yfinance as yf


def get_market_status() -> dict:
    """
    回傳 {"status": str, "last_trade_date": str}
    status: "即時" | "上一交易日" | "休市"
    """
    try:
        hist = yf.Ticker("0050.TW").history(period="5d")
        if hist is None or hist.empty:
            return {"status": "休市", "last_trade_date": ""}
        last_dt = hist.index[-1].date()
        last_trade_date = last_dt.strftime("%Y-%m-%d")
        status = "即時" if last_dt == date.today() else "上一交易日"
        return {"status": status, "last_trade_date": last_trade_date}
    except Exception:
        return {"status": "休市", "last_trade_date": ""}


def get_dashboard_data(tickers: list[str], etf_name_map: dict[str, str]) -> dict:
    """
    回傳完整儀表板資料。tickers 為空時回傳空結構。
    Never raises。
    """
    today = date.today().isoformat()

    if not tickers:
        return {
            "date": today,
            "market_status": "休市",
            "last_trade_date": "",
            "summary": {"count": 0, "up": 0, "down": 0, "total_volume_b": 0.0},
            "items": [],
            "history": {"dates": [], "series": []},
        }

    market = get_market_status()
    items: list[dict] = []
    history_closes: dict[str, list] = {}  # ticker → [(date_label, close), ...]

    for ticker in tickers:
        name = etf_name_map.get(ticker, ticker)
        try:
            hist = yf.Ticker(ticker).history(period="10d")
            if hist is None or hist.empty or len(hist) < 2:
                raise ValueError("insufficient data")

            close_series = hist["Close"]
            last_close = float(close_series.iloc[-1])
            prev_close = float(close_series.iloc[-2])
            volume     = int(hist["Volume"].iloc[-1])
            last_idx   = hist.index[-1]
            data_date  = last_idx.strftime("%-m/%-d")
            change     = round(last_close - prev_close, 2)
            change_pct = round((last_close - prev_close) / prev_close * 100, 2)

            items.append({
                "ticker":     ticker,
                "name":       name,
                "status":     market["status"],
                "price":      round(last_close, 2),
                "change":     change,
                "change_pct": change_pct,
                "volume":     volume,
                "data_date":  data_date,
            })

            # 取最後 5 筆做歷史圖
            tail5 = hist.tail(5)
            history_closes[ticker] = [
                (idx.strftime("%-m/%-d"), float(row["Close"]))
                for idx, row in tail5.iterrows()
            ]
        except Exception:
            items.append({
                "ticker":     ticker,
                "name":       name,
                "status":     market["status"],
                "price":      None,
                "change":     None,
                "change_pct": None,
                "volume":     None,
                "data_date":  None,
            })

    # Summary
    up   = sum(1 for i in items if i["change_pct"] is not None and i["change_pct"] > 0)
    down = sum(1 for i in items if i["change_pct"] is not None and i["change_pct"] < 0)
    total_vol_b = sum(i["volume"] / 1e8 for i in items if i["volume"] is not None)

    # History — 取第一個有資料的 ticker 的日期標籤
    date_labels: list[str] = []
    if history_closes:
        first_pairs = next(iter(history_closes.values()))
        date_labels = [d for d, _ in first_pairs]

    series = []
    for ticker, pairs in history_closes.items():
        if not pairs:
            continue
        base = pairs[0][1]
        if base == 0:
            continue
        values = [round((close - base) / base * 100, 2) for _, close in pairs]
        series.append({"ticker": ticker.replace(".TW", ""), "values": values})

    return {
        "date":            today,
        "market_status":   market["status"],
        "last_trade_date": market["last_trade_date"],
        "summary": {
            "count":          len(tickers),
            "up":             up,
            "down":           down,
            "total_volume_b": round(total_vol_b, 2),
        },
        "items":   items,
        "history": {"dates": date_labels, "series": series},
    }
```

- [ ] **Step 4: 確認測試通過**

```bash
pytest tests/test_dashboard_tool.py -v
```

Expected: 12 passed

- [ ] **Step 5: Commit**

```bash
git add tools/dashboard_tool.py tests/test_dashboard_tool.py
git commit -m "feat: dashboard_tool - get_market_status + get_dashboard_data"
```

---

### Task 2: API endpoints + 整合測試

**Files:**
- Modify: `api.py`（在 `@app.get("/etf")` 之前插入兩個 endpoint）
- Test: `tests/test_dashboard_api.py`

- [ ] **Step 1: 寫失敗 API 測試**

建立 `tests/test_dashboard_api.py`：

```python
# tests/test_dashboard_api.py
from unittest.mock import patch
import pytest

FAKE_DASHBOARD = {
    "date": "2026-06-16",
    "market_status": "上一交易日",
    "last_trade_date": "2026-06-13",
    "summary": {"count": 1, "up": 1, "down": 0, "total_volume_b": 0.37},
    "items": [{
        "ticker": "0050.TW", "name": "元大台灣50",
        "status": "上一交易日", "price": 105.25,
        "change": 0.48, "change_pct": 0.46,
        "volume": 36538293, "data_date": "6/13",
    }],
    "history": {
        "dates": ["6/9", "6/10", "6/11", "6/12", "6/13"],
        "series": [{"ticker": "0050", "values": [0.0, 0.5, 1.0, 0.8, 1.2]}],
    },
}

EMPTY_DASHBOARD = {
    "date": "2026-06-16",
    "market_status": "休市",
    "last_trade_date": "",
    "summary": {"count": 0, "up": 0, "down": 0, "total_volume_b": 0.0},
    "items": [],
    "history": {"dates": [], "series": []},
}


def _get_client():
    import importlib
    import api as api_module
    importlib.reload(api_module)
    from fastapi.testclient import TestClient
    return TestClient(api_module.app)


def test_dashboard_data_returns_200():
    client = _get_client()
    with patch("api.read_watchlist", return_value=["0050.TW"]), \
         patch("api.get_dashboard_data", return_value=FAKE_DASHBOARD):
        resp = client.get("/etf/dashboard/data")
    assert resp.status_code == 200


def test_dashboard_data_has_required_keys():
    client = _get_client()
    with patch("api.read_watchlist", return_value=["0050.TW"]), \
         patch("api.get_dashboard_data", return_value=FAKE_DASHBOARD):
        resp = client.get("/etf/dashboard/data")
    data = resp.json()
    for key in ["date", "market_status", "last_trade_date", "summary", "items", "history"]:
        assert key in data, f"missing: {key}"


def test_dashboard_data_empty_watchlist():
    client = _get_client()
    with patch("api.read_watchlist", return_value=[]), \
         patch("api.get_dashboard_data", return_value=EMPTY_DASHBOARD):
        resp = client.get("/etf/dashboard/data")
    assert resp.status_code == 200
    data = resp.json()
    assert data["summary"]["count"] == 0
    assert data["items"] == []


def test_dashboard_data_passes_tickers_to_tool():
    """確認 endpoint 把 watchlist tickers 傳給 get_dashboard_data。"""
    client = _get_client()
    with patch("api.read_watchlist", return_value=["0050.TW", "0056.TW"]) as mock_wl, \
         patch("api.get_dashboard_data", return_value=FAKE_DASHBOARD) as mock_fn:
        client.get("/etf/dashboard/data")
    args, _ = mock_fn.call_args
    assert args[0] == ["0050.TW", "0056.TW"]


def test_dashboard_page_returns_200():
    """GET /etf/dashboard 應回傳 HTML 頁面。"""
    import os
    os.makedirs("frontend", exist_ok=True)
    # 建立暫時 placeholder 以通過 FileResponse
    placeholder = "frontend/etf-dashboard.html"
    existed = os.path.exists(placeholder)
    if not existed:
        with open(placeholder, "w") as f:
            f.write("<html></html>")
    client = _get_client()
    resp = client.get("/etf/dashboard")
    if not existed:
        os.remove(placeholder)
    assert resp.status_code == 200


def test_dashboard_data_summary_structure():
    client = _get_client()
    with patch("api.read_watchlist", return_value=["0050.TW"]), \
         patch("api.get_dashboard_data", return_value=FAKE_DASHBOARD):
        resp = client.get("/etf/dashboard/data")
    summary = resp.json()["summary"]
    for key in ["count", "up", "down", "total_volume_b"]:
        assert key in summary, f"missing summary key: {key}"
```

- [ ] **Step 2: 確認測試失敗**

```bash
pytest tests/test_dashboard_api.py -v 2>&1 | head -20
```

Expected: `404 Not Found` 或 import error（endpoint 尚未建立）

- [ ] **Step 3: 修改 `api.py` — 新增 import 和兩個 endpoint**

在 `api.py` 的現有 import 區塊頂端，找到這一行：

```python
from tools.watchlist_tool import (
```

在它**之前**插入：

```python
from tools.dashboard_tool import get_dashboard_data
```

接著在 `api.py` 找到 `@app.get("/etf")` 這個 endpoint（回傳 `etf.html` 的那個），在它**之前**插入以下兩個 endpoint：

```python
@app.get("/etf/dashboard")
def etf_dashboard_page():
    return FileResponse("frontend/etf-dashboard.html")


@app.get("/etf/dashboard/data")
def etf_dashboard_data():
    tickers = read_watchlist()
    return get_dashboard_data(tickers, _etf_name_map())
```

**注意：** 這兩個 endpoint 必須在 `@app.get("/etf")` 之前，否則 FastAPI 的路由比對會先被 `/etf` 攔截。

- [ ] **Step 4: 確認 API 測試通過**

```bash
pytest tests/test_dashboard_api.py -v
```

Expected: 6 passed

- [ ] **Step 5: 跑完整測試套件確認無回歸**

```bash
pytest tests/ -v
```

Expected: all passed

- [ ] **Step 6: Commit**

```bash
git add api.py tests/test_dashboard_api.py
git commit -m "feat: api - GET /etf/dashboard and GET /etf/dashboard/data endpoints"
```

---

### Task 3: `frontend/etf-dashboard.html`

**Files:**
- Create: `frontend/etf-dashboard.html`

此為純前端，無後端邏輯需要測試。功能驗證靠目視（Step 3）。

- [ ] **Step 1: 建立 `frontend/etf-dashboard.html`**

```html
<!DOCTYPE html>
<html lang="zh-TW">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>ETF 追蹤儀表板</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
           background: #0f1117; color: #e1e4e8; min-height: 100vh; }

    /* ── Header ── */
    header { background: #161b22; border-bottom: 1px solid #30363d;
             padding: 14px 24px; display: flex; align-items: center; gap: 16px; }
    header a { color: #58a6ff; text-decoration: none; font-size: 13px; }
    header a:hover { text-decoration: underline; }
    header h1 { font-size: 18px; font-weight: 700; flex: 1; }
    #header-date { font-size: 12px; color: #8b949e; }
    #market-badge { font-size: 12px; padding: 3px 10px; border-radius: 10px; font-weight: 600; }
    .badge-live   { background: #1f4f8f; color: #58a6ff; }
    .badge-prev   { background: #21262d; color: #8b949e; }
    .badge-closed { background: #3d1f00; color: #f0883e; }

    /* ── KPI ── */
    .kpi-row { display: flex; gap: 16px; padding: 20px 24px; flex-wrap: wrap; }
    .kpi-card { background: #161b22; border: 1px solid #30363d; border-radius: 10px;
                padding: 16px 22px; flex: 1; min-width: 160px; }
    .kpi-label { font-size: 11px; color: #8b949e; text-transform: uppercase;
                 letter-spacing: 0.5px; margin-bottom: 6px; font-weight: 600; }
    .kpi-value { font-size: 28px; font-weight: 700; }

    /* ── Table section ── */
    .section { padding: 0 24px 24px; }
    .section-title { font-size: 13px; color: #8b949e; text-transform: uppercase;
                     letter-spacing: 0.5px; font-weight: 600; padding: 16px 0 10px; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    thead th { background: #161b22; border-bottom: 2px solid #30363d;
               padding: 10px 12px; text-align: right; color: #8b949e;
               font-weight: 600; white-space: nowrap; }
    thead th:first-child,
    thead th:nth-child(2),
    thead th:nth-child(3) { text-align: left; }
    tbody tr { border-bottom: 1px solid #21262d; }
    tbody tr:hover { background: #161b22; }
    tbody td { padding: 9px 12px; text-align: right; }
    tbody td:first-child,
    tbody td:nth-child(2),
    tbody td:nth-child(3) { text-align: left; }
    .ticker-cell { color: #58a6ff; font-weight: 600; }
    .status-badge { display: inline-block; padding: 2px 7px; border-radius: 10px;
                    font-size: 10px; font-weight: 600; }
    .up   { color: #3fb950; }
    .down { color: #f85149; }
    .na   { color: #6e7681; }

    /* ── Charts ── */
    .charts-row { display: flex; gap: 16px; padding: 0 24px 24px; flex-wrap: wrap; }
    .chart-box { background: #161b22; border: 1px solid #30363d; border-radius: 10px;
                 padding: 16px; flex: 1; min-width: 300px; }
    .chart-title { font-size: 12px; color: #8b949e; font-weight: 600; margin-bottom: 12px; }

    /* ── Empty state ── */
    #empty-state { padding: 60px 24px; text-align: center; color: #6e7681; font-size: 14px; }
    #empty-state a { color: #58a6ff; text-decoration: none; }
    #empty-state a:hover { text-decoration: underline; }

    /* ── Footer ── */
    footer { padding: 10px 24px; display: flex; align-items: center; gap: 8px;
             font-size: 11px; color: #6e7681; border-top: 1px solid #21262d; }
    .status-dot { width: 7px; height: 7px; border-radius: 50%; background: #3fb950;
                  display: inline-block; flex-shrink: 0; }
    .status-dot.err { background: #f85149; }
  </style>
</head>
<body>

<header>
  <a href="/etf">← 篩選器</a>
  <h1>主動型 ETF 追蹤儀表板</h1>
  <span id="header-date"></span>
  <span id="market-badge" class="badge-prev">—</span>
</header>

<div class="kpi-row">
  <div class="kpi-card">
    <div class="kpi-label">追蹤 ETF 數</div>
    <div class="kpi-value" id="kpi-count">—</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-label">今日漲跌</div>
    <div class="kpi-value" id="kpi-updown">—</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-label">總成交量（億）</div>
    <div class="kpi-value" id="kpi-volume">—</div>
  </div>
</div>

<div class="section">
  <div class="section-title">持倉明細</div>
  <div id="empty-state" style="display:none">
    尚未加入任何 ETF，請至 <a href="/etf">ETF 篩選器</a> 點擊 ☆ 加入追蹤
  </div>
  <table id="detail-table" style="display:none">
    <thead>
      <tr>
        <th>代號</th><th>名稱</th><th>狀態</th>
        <th>收盤價</th><th>漲跌</th><th>漲跌幅</th>
        <th>成交量</th><th>資料日期</th>
      </tr>
    </thead>
    <tbody id="detail-tbody"></tbody>
  </table>
</div>

<div class="charts-row">
  <div class="chart-box">
    <div class="chart-title">近 5 日累積漲跌幅（%）</div>
    <canvas id="line-chart"></canvas>
  </div>
  <div class="chart-box">
    <div class="chart-title">成交量分佈（萬張）</div>
    <canvas id="bar-chart"></canvas>
  </div>
</div>

<footer>
  <span class="status-dot" id="status-dot"></span>
  <span id="footer-time">上次更新：—</span>
</footer>

<script>
  const CHART_COLORS = [
    '#58a6ff','#3fb950','#f0c040','#f85149','#bc8cff',
    '#ff9500','#39d353','#ff6b6b','#4ecdc4','#ffd700',
  ];

  let lineChart = null;
  let barChart  = null;

  function fmtChange(v) {
    if (v == null) return '<span class="na">—</span>';
    const cls  = v > 0 ? 'up' : v < 0 ? 'down' : '';
    const sign = v > 0 ? '+' : '';
    return `<span class="${cls}">${sign}${v.toFixed(2)}</span>`;
  }

  function fmtPct(v) {
    if (v == null) return '<span class="na">—</span>';
    const cls  = v > 0 ? 'up' : v < 0 ? 'down' : '';
    const sign = v > 0 ? '+' : '';
    return `<span class="${cls}">${sign}${v.toFixed(2)}%</span>`;
  }

  function statusBadgeHtml(status) {
    const cls = status === '即時'     ? 'badge-live'
              : status === '上一交易日' ? 'badge-prev'
              :                          'badge-closed';
    return `<span class="status-badge ${cls}">${status}</span>`;
  }

  function render(data) {
    // Header
    document.getElementById('header-date').textContent = data.date;
    const badge = document.getElementById('market-badge');
    const dateLabel = data.last_trade_date
      ? ' ' + data.last_trade_date.slice(5).replace('-', '/')
      : '';
    badge.textContent = data.market_status + dateLabel;
    badge.className = data.market_status === '即時'     ? 'badge-live'
                    : data.market_status === '上一交易日' ? 'badge-prev'
                    :                                       'badge-closed';

    // KPI
    document.getElementById('kpi-count').textContent = data.summary.count;
    document.getElementById('kpi-updown').innerHTML =
      `<span class="up">${data.summary.up}個↑</span>&nbsp;<span class="down">${data.summary.down}個↓</span>`;
    document.getElementById('kpi-volume').textContent =
      data.summary.total_volume_b.toFixed(2);

    // Empty / table visibility
    const isEmpty = data.items.length === 0;
    document.getElementById('empty-state').style.display  = isEmpty ? 'block' : 'none';
    document.getElementById('detail-table').style.display = isEmpty ? 'none'  : 'table';

    // Table rows
    document.getElementById('detail-tbody').innerHTML = data.items.map(item => `
      <tr>
        <td class="ticker-cell">${item.ticker.replace('.TW','')}</td>
        <td>${item.name}</td>
        <td>${statusBadgeHtml(item.status)}</td>
        <td>${item.price != null ? item.price.toFixed(2) : '<span class="na">—</span>'}</td>
        <td>${fmtChange(item.change)}</td>
        <td>${fmtPct(item.change_pct)}</td>
        <td>${item.volume != null ? Math.round(item.volume / 10000).toLocaleString() + '萬' : '<span class="na">—</span>'}</td>
        <td>${item.data_date || '<span class="na">—</span>'}</td>
      </tr>
    `).join('');

    // Charts
    renderLineChart(data.history);
    renderBarChart(data.items);
  }

  function renderLineChart(history) {
    if (lineChart) lineChart.destroy();
    if (!history.series.length) return;
    const ctx = document.getElementById('line-chart').getContext('2d');
    lineChart = new Chart(ctx, {
      type: 'line',
      data: {
        labels: history.dates,
        datasets: history.series.map((s, i) => ({
          label: s.ticker,
          data: s.values,
          borderColor: CHART_COLORS[i % CHART_COLORS.length],
          backgroundColor: 'transparent',
          tension: 0.3,
          pointRadius: 3,
        })),
      },
      options: {
        plugins: {
          legend: { labels: { color: '#8b949e', font: { size: 11 } } },
        },
        scales: {
          x: { ticks: { color: '#8b949e' }, grid: { color: '#21262d' } },
          y: {
            ticks: { color: '#8b949e', callback: v => v + '%' },
            grid: { color: '#21262d' },
          },
        },
      },
    });
  }

  function renderBarChart(items) {
    if (barChart) barChart.destroy();
    const valid = items.filter(i => i.volume != null);
    if (!valid.length) return;
    const ctx = document.getElementById('bar-chart').getContext('2d');
    barChart = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: valid.map(i => i.ticker.replace('.TW', '')),
        datasets: [{
          label: '成交量（萬張）',
          data: valid.map(i => Math.round(i.volume / 10000)),
          backgroundColor: valid.map((_, i) => CHART_COLORS[i % CHART_COLORS.length]),
        }],
      },
      options: {
        plugins: { legend: { display: false } },
        scales: {
          x: { ticks: { color: '#8b949e' }, grid: { color: '#21262d' } },
          y: { ticks: { color: '#8b949e' }, grid: { color: '#21262d' } },
        },
      },
    });
  }

  async function refresh() {
    try {
      const resp = await fetch('/etf/dashboard/data');
      if (!resp.ok) throw new Error(resp.status);
      const data = await resp.json();
      render(data);
      document.getElementById('status-dot').className = 'status-dot';
      document.getElementById('footer-time').textContent =
        '上次更新：' + new Date().toLocaleTimeString('zh-TW');
    } catch (e) {
      document.getElementById('status-dot').className = 'status-dot err';
    }
  }

  refresh();
  setInterval(refresh, 30_000);
</script>
</body>
</html>
```

- [ ] **Step 2: 目視確認頁面正常**

啟動伺服器：

```bash
uvicorn api:app --reload --port 8000
```

開啟瀏覽器：`http://localhost:8000/etf/dashboard`

確認：
- 頁面不白屏、不 404
- KPI 卡片顯示數字（若自選清單有資料）
- 表格列出各 ETF
- 折線圖和長條圖渲染（若自選清單有資料）
- 右下角狀態燈為綠色

- [ ] **Step 3: Commit**

```bash
git add frontend/etf-dashboard.html
git commit -m "feat: etf-dashboard.html - KPI cards, table, charts, 30s auto-refresh"
```

---

### Task 4: `frontend/etf.html` 新增導航連結

**Files:**
- Modify: `frontend/etf.html`（第 94-98 行的 `<header>` 區塊）

- [ ] **Step 1: 在 `frontend/etf.html` 的 header 加入儀表板連結**

找到 `frontend/etf.html` 的 `<header>` 區塊：

```html
<header>
  <a href="/">← 返回分析</a>
  <h1>台股 ETF 篩選器</h1>
  <button id="close-btn">收盤記錄</button>
</header>
```

改為：

```html
<header>
  <a href="/">← 返回分析</a>
  <h1>台股 ETF 篩選器</h1>
  <a href="/etf/dashboard" style="margin-left:auto;margin-right:12px">儀表板 →</a>
  <button id="close-btn">收盤記錄</button>
</header>
```

- [ ] **Step 2: 確認連結可點擊**

在瀏覽器開啟 `http://localhost:8000/etf`，確認 header 右側出現「儀表板 →」連結，點擊後跳轉至 `/etf/dashboard`。

- [ ] **Step 3: 跑完整測試套件**

```bash
pytest tests/ -v
```

Expected: all passed（既有測試不應受影響）

- [ ] **Step 4: Commit**

```bash
git add frontend/etf.html
git commit -m "feat: etf.html - add dashboard nav link in header"
```

---

## Self-Review

### Spec coverage check

| Spec 需求 | 對應 Task |
|-----------|-----------|
| `GET /etf/dashboard` → FileResponse | Task 2 Step 3 |
| `GET /etf/dashboard/data` → 完整資料 | Task 2 Step 3 |
| `get_market_status()` → 即時/上一交易日/休市 | Task 1 Step 3 |
| `get_dashboard_data()` → 完整 dict | Task 1 Step 3 |
| 自選清單為空 → 空結構 | Task 1 tests + Task 2 tests |
| KPI 摘要卡 | Task 3 |
| 詳細表格 | Task 3 |
| 近 5 日折線圖 | Task 3 |
| 成交量長條圖 | Task 3 |
| 每 30 秒刷新 | Task 3 (`setInterval(refresh, 30_000)`) |
| 狀態燈 (紅/綠) | Task 3 footer |
| 空自選清單前端提示 | Task 3 `#empty-state` |
| `etf.html` 加導航連結 | Task 4 |
| 漲跌顏色規則 (#3fb950 / #f85149) | Task 3 `.up` / `.down` |
| 狀態 badge 顏色 | Task 3 `.badge-live/.badge-prev/.badge-closed` |

所有 spec 需求均有對應任務，無遺漏。

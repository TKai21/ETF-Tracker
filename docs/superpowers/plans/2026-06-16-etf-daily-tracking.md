# ETF 每日動態追蹤 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在現有 `/etf` 篩選頁頂部加入「今日自選追蹤」區塊，支援盤中 30 秒自動刷新、使用者自選清單（後端持久化）、收盤後歷史記錄。

**Architecture:** `tools/watchlist_tool.py` 負責讀寫 `data/watchlist.json` 和 `data/etf_history.json` 及抓取即時數據；`api.py` 新增 3 個 endpoint；`frontend/etf.html` 新增追蹤卡片區塊與表格 ★/☆ 欄。

**Tech Stack:** Python / FastAPI / yfinance / vanilla JS（沿用現有暗色主題）

---

## 檔案結構

| 路徑 | 動作 | 職責 |
|------|------|------|
| `data/watchlist.json` | 新建 | 自選 ETF 代碼清單 `["0050.TW", ...]` |
| `data/etf_history.json` | 新建 | 收盤歷史記錄陣列 |
| `tools/watchlist_tool.py` | 新建 | `read_watchlist`, `write_watchlist`, `fetch_live_data`, `record_close` |
| `tests/test_watchlist_tool.py` | 新建 | watchlist_tool 單元測試 |
| `tests/test_watchlist_api.py` | 新建 | 3 個新 endpoint 整合測試 |
| `api.py` | 修改 | 新增 `/etf/watchlist/live`, `/etf/watchlist/toggle`, `/etf/close` |
| `frontend/etf.html` | 修改 | 新增追蹤區塊、★/☆ 欄、30 秒刷新 JS |

---

## Task 1：建立資料檔案 + `tools/watchlist_tool.py`（TDD）

**Files:**
- Create: `data/watchlist.json`
- Create: `data/etf_history.json`
- Create: `tools/watchlist_tool.py`
- Create: `tests/test_watchlist_tool.py`

### Step 1: 建立空資料檔案

```bash
echo '[]' > /Users/wutingkai/Desktop/ML/Stock/data/watchlist.json
echo '[]' > /Users/wutingkai/Desktop/ML/Stock/data/etf_history.json
```

### Step 2: 寫失敗測試

建立 `tests/test_watchlist_tool.py`：

```python
# tests/test_watchlist_tool.py
import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
import pandas as pd
import tempfile
import os


# ── helpers ──────────────────────────────────────────────────────────────────

def _make_hist(n=252, start=100.0):
    dates = pd.date_range("2025-01-01", periods=n, freq="B")
    close = [start * (1 + 0.001 * i) for i in range(n)]
    high  = [p * 1.01 for p in close]
    low   = [p * 0.99 for p in close]
    vol   = [1_000_000] * n
    return pd.DataFrame({"Close": close, "High": high, "Low": low, "Volume": vol}, index=dates)


# ── read_watchlist / write_watchlist ─────────────────────────────────────────

def test_read_watchlist_returns_list(tmp_path, monkeypatch):
    from tools import watchlist_tool
    wl_file = tmp_path / "watchlist.json"
    wl_file.write_text('["0050.TW"]', encoding="utf-8")
    monkeypatch.setattr(watchlist_tool, "_WATCHLIST_PATH", wl_file)
    result = watchlist_tool.read_watchlist()
    assert result == ["0050.TW"]


def test_read_watchlist_creates_file_if_missing(tmp_path, monkeypatch):
    from tools import watchlist_tool
    wl_file = tmp_path / "watchlist.json"
    monkeypatch.setattr(watchlist_tool, "_WATCHLIST_PATH", wl_file)
    result = watchlist_tool.read_watchlist()
    assert result == []
    assert wl_file.exists()


def test_write_watchlist_persists(tmp_path, monkeypatch):
    from tools import watchlist_tool
    wl_file = tmp_path / "watchlist.json"
    wl_file.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(watchlist_tool, "_WATCHLIST_PATH", wl_file)
    watchlist_tool.write_watchlist(["0050.TW", "0056.TW"])
    assert json.loads(wl_file.read_text()) == ["0050.TW", "0056.TW"]


# ── fetch_live_data ───────────────────────────────────────────────────────────

def test_fetch_live_data_required_keys():
    from tools.watchlist_tool import fetch_live_data
    fake_hist = _make_hist()
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = fake_hist
    with patch("tools.watchlist_tool.yf.Ticker", return_value=mock_ticker):
        result = fetch_live_data(["0050.TW"], {"0050.TW": "元大台灣50"})
    item = result[0]
    for key in ["ticker", "name", "price", "change_pct", "volume", "is_52w_high", "is_52w_low"]:
        assert key in item, f"missing: {key}"


def test_fetch_live_data_name_from_map():
    from tools.watchlist_tool import fetch_live_data
    fake_hist = _make_hist()
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = fake_hist
    with patch("tools.watchlist_tool.yf.Ticker", return_value=mock_ticker):
        result = fetch_live_data(["0050.TW"], {"0050.TW": "元大台灣50"})
    assert result[0]["name"] == "元大台灣50"


def test_fetch_live_data_handles_error():
    from tools.watchlist_tool import fetch_live_data
    mock_ticker = MagicMock()
    mock_ticker.history.side_effect = Exception("fail")
    with patch("tools.watchlist_tool.yf.Ticker", return_value=mock_ticker):
        result = fetch_live_data(["BAD.TW"], {})
    assert result[0]["price"] is None
    assert result[0]["is_52w_high"] is False


def test_fetch_live_data_empty_history():
    from tools.watchlist_tool import fetch_live_data
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = pd.DataFrame()
    with patch("tools.watchlist_tool.yf.Ticker", return_value=mock_ticker):
        result = fetch_live_data(["EMPTY.TW"], {})
    assert result[0]["price"] is None


# ── record_close ──────────────────────────────────────────────────────────────

def test_record_close_writes_history(tmp_path, monkeypatch):
    from tools import watchlist_tool
    hist_file = tmp_path / "etf_history.json"
    hist_file.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(watchlist_tool, "_HISTORY_PATH", hist_file)

    fake_live = [
        {"ticker": "0050.TW", "name": "元大台灣50",
         "price": 105.0, "change_pct": 0.5, "volume": 1000000,
         "is_52w_high": False, "is_52w_low": False}
    ]
    with patch("tools.watchlist_tool.fetch_live_data", return_value=fake_live):
        result = watchlist_tool.record_close(["0050.TW"], {"0050.TW": "元大台灣50"})

    history = json.loads(hist_file.read_text())
    assert len(history) == 1
    assert history[0]["ticker"] == "0050.TW"
    assert history[0]["close"] == 105.0
    assert result["recorded"] == 1


def test_record_close_deduplicates_same_day(tmp_path, monkeypatch):
    from tools import watchlist_tool
    existing = [{"date": "2026-06-16", "ticker": "0050.TW", "name": "元大台灣50",
                 "close": 100.0, "change_pct": 0.0, "volume": 500000}]
    hist_file = tmp_path / "etf_history.json"
    hist_file.write_text(json.dumps(existing), encoding="utf-8")
    monkeypatch.setattr(watchlist_tool, "_HISTORY_PATH", hist_file)

    fake_live = [
        {"ticker": "0050.TW", "name": "元大台灣50",
         "price": 105.0, "change_pct": 0.5, "volume": 1000000,
         "is_52w_high": False, "is_52w_low": False}
    ]
    with patch("tools.watchlist_tool.fetch_live_data", return_value=fake_live):
        with patch("tools.watchlist_tool.date") as mock_date:
            mock_date.today.return_value.isoformat.return_value = "2026-06-16"
            watchlist_tool.record_close(["0050.TW"], {"0050.TW": "元大台灣50"})

    history = json.loads(hist_file.read_text())
    records_today = [r for r in history if r["date"] == "2026-06-16" and r["ticker"] == "0050.TW"]
    assert len(records_today) == 1
    assert records_today[0]["close"] == 105.0


def test_record_close_skips_null_price(tmp_path, monkeypatch):
    from tools import watchlist_tool
    hist_file = tmp_path / "etf_history.json"
    hist_file.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(watchlist_tool, "_HISTORY_PATH", hist_file)

    fake_live = [
        {"ticker": "BAD.TW", "name": "壞的ETF",
         "price": None, "change_pct": None, "volume": None,
         "is_52w_high": False, "is_52w_low": False}
    ]
    with patch("tools.watchlist_tool.fetch_live_data", return_value=fake_live):
        result = watchlist_tool.record_close(["BAD.TW"], {})

    history = json.loads(hist_file.read_text())
    assert len(history) == 0
    assert result["recorded"] == 0
```

### Step 3: 執行測試，確認全部失敗

```bash
cd /Users/wutingkai/Desktop/ML/Stock && pytest tests/test_watchlist_tool.py -v
```

預期：`ModuleNotFoundError: No module named 'tools.watchlist_tool'`

### Step 4: 實作 `tools/watchlist_tool.py`

```python
# tools/watchlist_tool.py
import json
from datetime import date
from pathlib import Path

import yfinance as yf

_BASE = Path(__file__).parent.parent / "data"
_WATCHLIST_PATH = _BASE / "watchlist.json"
_HISTORY_PATH   = _BASE / "etf_history.json"


def read_watchlist() -> list[str]:
    """Read watchlist from disk; create empty file if missing."""
    if not _WATCHLIST_PATH.exists():
        _WATCHLIST_PATH.write_text("[]", encoding="utf-8")
        return []
    return json.loads(_WATCHLIST_PATH.read_text(encoding="utf-8"))


def write_watchlist(tickers: list[str]) -> None:
    """Persist watchlist to disk."""
    _WATCHLIST_PATH.write_text(
        json.dumps(tickers, ensure_ascii=False), encoding="utf-8"
    )


def fetch_live_data(tickers: list[str], etf_name_map: dict[str, str]) -> list[dict]:
    """
    Fetch live price, change%, volume, 52-week high/low flags for each ticker.
    Never raises — failed tickers return None values.
    """
    results = []
    for ticker in tickers:
        name = etf_name_map.get(ticker, ticker)
        try:
            hist = yf.Ticker(ticker).history(period="1y")
            if hist is None or hist.empty or len(hist) < 2:
                raise ValueError("insufficient data")

            close  = hist["Close"]
            high   = hist["High"]
            low    = hist["Low"]
            volume = hist["Volume"]

            price      = round(float(close.iloc[-1]), 2)
            change_pct = round(float((close.iloc[-1] - close.iloc[-2]) / close.iloc[-2] * 100), 2)
            vol        = int(volume.iloc[-1])
            w52_high   = float(high.max())
            w52_low    = float(low.min())

            results.append({
                "ticker":      ticker,
                "name":        name,
                "price":       price,
                "change_pct":  change_pct,
                "volume":      vol,
                "is_52w_high": float(high.iloc[-1]) >= w52_high,
                "is_52w_low":  float(low.iloc[-1])  <= w52_low,
            })
        except Exception:
            results.append({
                "ticker":      ticker,
                "name":        name,
                "price":       None,
                "change_pct":  None,
                "volume":      None,
                "is_52w_high": False,
                "is_52w_low":  False,
            })
    return results


def record_close(tickers: list[str], etf_name_map: dict[str, str]) -> dict:
    """
    Fetch today's close for each ticker and append to etf_history.json.
    Deduplicates by date + ticker. Skips tickers with null price.
    """
    today = date.today().isoformat()
    live  = fetch_live_data(tickers, etf_name_map)

    if not _HISTORY_PATH.exists():
        history = []
    else:
        history = json.loads(_HISTORY_PATH.read_text(encoding="utf-8"))

    # Remove existing records for today's tickers (dedup)
    ticker_set = set(tickers)
    history = [r for r in history if not (r["date"] == today and r["ticker"] in ticker_set)]

    count = 0
    for item in live:
        if item["price"] is None:
            continue
        history.append({
            "date":       today,
            "ticker":     item["ticker"],
            "name":       item["name"],
            "close":      item["price"],
            "change_pct": item["change_pct"],
            "volume":     item["volume"],
        })
        count += 1

    _HISTORY_PATH.write_text(
        json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return {"recorded": count, "date": today}
```

### Step 5: 執行測試，確認全部通過

```bash
cd /Users/wutingkai/Desktop/ML/Stock && pytest tests/test_watchlist_tool.py -v
```

預期：9 個測試全部 PASS

### Step 6: Commit

```bash
cd /Users/wutingkai/Desktop/ML/Stock && git add data/watchlist.json data/etf_history.json tools/watchlist_tool.py tests/test_watchlist_tool.py && git commit -m "feat: watchlist_tool - read/write watchlist, live data, record close"
```

---

## Task 2：新增 3 個 API Endpoints（TDD）

**Files:**
- Modify: `api.py`
- Create: `tests/test_watchlist_api.py`

### Step 1: 寫失敗測試

建立 `tests/test_watchlist_api.py`：

```python
# tests/test_watchlist_api.py
from unittest.mock import patch
import pytest


FAKE_LIVE = [
    {"ticker": "0050.TW", "name": "元大台灣50", "price": 105.25,
     "change_pct": 0.48, "volume": 12340000, "is_52w_high": False, "is_52w_low": False}
]


def _get_client():
    import importlib
    import api as api_module
    importlib.reload(api_module)
    from fastapi.testclient import TestClient
    return TestClient(api_module.app)


def test_watchlist_live_returns_200():
    with patch("api.read_watchlist", return_value=["0050.TW"]), \
         patch("api.fetch_live_data", return_value=FAKE_LIVE):
        client = _get_client()
        resp = client.get("/etf/watchlist/live")
    assert resp.status_code == 200


def test_watchlist_live_returns_list():
    with patch("api.read_watchlist", return_value=["0050.TW"]), \
         patch("api.fetch_live_data", return_value=FAKE_LIVE):
        client = _get_client()
        resp = client.get("/etf/watchlist/live")
    assert isinstance(resp.json(), list)


def test_watchlist_live_empty_when_no_watchlist():
    with patch("api.read_watchlist", return_value=[]), \
         patch("api.fetch_live_data", return_value=[]):
        client = _get_client()
        resp = client.get("/etf/watchlist/live")
    assert resp.json() == []


def test_watchlist_live_item_keys():
    with patch("api.read_watchlist", return_value=["0050.TW"]), \
         patch("api.fetch_live_data", return_value=FAKE_LIVE):
        client = _get_client()
        resp = client.get("/etf/watchlist/live")
    item = resp.json()[0]
    for key in ["ticker", "name", "price", "change_pct", "volume", "is_52w_high", "is_52w_low"]:
        assert key in item, f"missing: {key}"


def test_watchlist_toggle_add():
    with patch("api.read_watchlist", return_value=[]), \
         patch("api.write_watchlist") as mock_write:
        client = _get_client()
        resp = client.post("/etf/watchlist/toggle", json={"ticker": "0050.TW"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["action"] == "added"
    assert data["ticker"] == "0050.TW"
    mock_write.assert_called_once_with(["0050.TW"])


def test_watchlist_toggle_remove():
    with patch("api.read_watchlist", return_value=["0050.TW"]), \
         patch("api.write_watchlist") as mock_write:
        client = _get_client()
        resp = client.post("/etf/watchlist/toggle", json={"ticker": "0050.TW"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["action"] == "removed"
    mock_write.assert_called_once_with([])


def test_etf_close_returns_recorded():
    with patch("api.read_watchlist", return_value=["0050.TW"]), \
         patch("api.record_close", return_value={"recorded": 1, "date": "2026-06-16"}):
        client = _get_client()
        resp = client.post("/etf/close")
    assert resp.status_code == 200
    data = resp.json()
    assert "recorded" in data
    assert "date" in data


def test_etf_close_empty_watchlist():
    with patch("api.read_watchlist", return_value=[]), \
         patch("api.record_close", return_value={"recorded": 0, "date": "2026-06-16"}):
        client = _get_client()
        resp = client.post("/etf/close")
    assert resp.json()["recorded"] == 0
```

### Step 2: 執行測試，確認全部失敗

```bash
cd /Users/wutingkai/Desktop/ML/Stock && pytest tests/test_watchlist_api.py -v
```

預期：ImportError 或 404（endpoints 尚未存在）

### Step 3: 修改 `api.py`

**A — 在頂部 import 區塊加入（緊接在 `from tools.etf_tool import fetch_etf_metrics` 之後）：**

```python
from pydantic import BaseModel
from tools.watchlist_tool import (
    fetch_live_data,
    read_watchlist,
    record_close,
    write_watchlist,
)
```

**B — 在 `@app.get("/etf")` 之前加入（ETF 名稱查表 helper 和 3 個 endpoint）：**

```python
def _etf_name_map() -> dict[str, str]:
    """Build ticker→name mapping from the static ETF list."""
    return {e["ticker"]: e["name"] for e in ETF_LIST}


class TickerRequest(BaseModel):
    ticker: str


@app.get("/etf/watchlist/live")
def etf_watchlist_live():
    """Return live data for all watchlist ETFs."""
    tickers = read_watchlist()
    if not tickers:
        return []
    return fetch_live_data(tickers, _etf_name_map())


@app.post("/etf/watchlist/toggle")
def etf_watchlist_toggle(body: TickerRequest):
    """Add or remove a ticker from the watchlist."""
    tickers = read_watchlist()
    if body.ticker in tickers:
        tickers.remove(body.ticker)
        action = "removed"
    else:
        tickers.append(body.ticker)
        action = "added"
    write_watchlist(tickers)
    return {"action": action, "ticker": body.ticker, "watchlist": tickers}


@app.post("/etf/close")
def etf_close():
    """Record today's close prices for all watchlist ETFs."""
    tickers = read_watchlist()
    if not tickers:
        from datetime import date
        return {"recorded": 0, "date": date.today().isoformat()}
    return record_close(tickers, _etf_name_map())
```

### Step 4: 執行 watchlist API 測試

```bash
cd /Users/wutingkai/Desktop/ML/Stock && pytest tests/test_watchlist_api.py -v
```

預期：8 個測試全部 PASS

### Step 5: 執行全測試，確認無回歸

```bash
cd /Users/wutingkai/Desktop/ML/Stock && pytest tests/ -v
```

預期：全部 PASS

### Step 6: Commit

```bash
cd /Users/wutingkai/Desktop/ML/Stock && git add api.py tests/test_watchlist_api.py && git commit -m "feat: /etf/watchlist/live, /toggle, /close endpoints"
```

---

## Task 3：修改 `frontend/etf.html`

**Files:**
- Modify: `frontend/etf.html`

> 純前端 UI，無自動化測試。用瀏覽器手動驗證。

### Step 1: 完整替換 `frontend/etf.html`

將 `frontend/etf.html` 完整替換為以下內容：

```html
<!DOCTYPE html>
<html lang="zh-TW">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>台股 ETF 篩選器</title>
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
    #close-btn { background: #21262d; border: 1px solid #30363d; border-radius: 6px;
                 color: #e1e4e8; padding: 6px 14px; font-size: 12px; cursor: pointer; }
    #close-btn:hover { background: #30363d; }

    /* ── Tracking section ── */
    #tracking { background: #161b22; border-bottom: 1px solid #30363d; padding: 14px 24px; }
    #tracking-header { display: flex; align-items: center; justify-content: space-between;
                       margin-bottom: 10px; }
    #tracking-title { font-size: 12px; color: #8b949e; text-transform: uppercase;
                      letter-spacing: 0.6px; font-weight: 600; }
    #tracking-meta { font-size: 11px; color: #6e7681; display: flex; align-items: center; gap: 6px; }
    .status-dot { width: 7px; height: 7px; border-radius: 50%; background: #3fb950; display: inline-block; }
    .status-dot.err { background: #f85149; }
    #tracking-cards { display: flex; gap: 10px; flex-wrap: wrap; }
    .track-card { background: #0f1117; border: 1px solid #30363d; border-radius: 8px;
                  padding: 12px 16px; min-width: 140px; }
    .track-card .tc-ticker { font-size: 15px; font-weight: 700; color: #58a6ff; }
    .track-card .tc-name   { font-size: 11px; color: #8b949e; margin: 2px 0 6px; }
    .track-card .tc-price  { font-size: 18px; font-weight: 600; }
    .track-card .tc-change { font-size: 12px; margin-top: 2px; }
    .track-card .tc-vol    { font-size: 11px; color: #8b949e; margin-top: 4px; }
    .track-card .tc-badge  { font-size: 10px; margin-top: 4px; }
    #tracking-empty { font-size: 12px; color: #6e7681; padding: 8px 0; }

    /* ── Toolbar ── */
    .toolbar { display: flex; gap: 10px; padding: 16px 24px;
               background: #0f1117; border-bottom: 1px solid #30363d; flex-wrap: wrap; }
    .toolbar input { background: #161b22; border: 1px solid #30363d; border-radius: 6px;
                     color: #e1e4e8; padding: 7px 12px; font-size: 13px; width: 220px; }
    .toolbar input:focus { outline: none; border-color: #58a6ff; }
    .toolbar select { background: #161b22; border: 1px solid #30363d; border-radius: 6px;
                      color: #e1e4e8; padding: 7px 12px; font-size: 13px; cursor: pointer; }
    .toolbar button { background: #1f6feb; border: none; border-radius: 6px; color: #fff;
                      padding: 7px 18px; font-size: 13px; cursor: pointer; }
    .toolbar button:hover { background: #388bfd; }

    #status { padding: 8px 24px; font-size: 12px; color: #8b949e; min-height: 28px; }

    /* ── Table ── */
    .table-wrap { padding: 0 24px 24px; overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    thead th { position: sticky; top: 0; background: #161b22; border-bottom: 2px solid #30363d;
               padding: 10px 12px; text-align: right; color: #8b949e; font-weight: 600;
               white-space: nowrap; cursor: pointer; user-select: none; }
    thead th:first-child { cursor: default; width: 32px; text-align: center; }
    thead th:nth-child(2), thead th:nth-child(3), thead th:nth-child(4) { text-align: left; }
    thead th:hover { color: #e1e4e8; }
    thead th:first-child:hover { color: #8b949e; }
    thead th.sort-asc::after  { content: " ▲"; color: #58a6ff; }
    thead th.sort-desc::after { content: " ▼"; color: #58a6ff; }

    tbody tr { border-bottom: 1px solid #21262d; cursor: pointer; transition: background 0.1s; }
    tbody tr:hover { background: #161b22; }
    tbody tr.watched { border-left: 2px solid #1f6feb44; }
    tbody td { padding: 9px 12px; text-align: right; }
    tbody td:first-child { text-align: center; padding: 9px 8px; }
    tbody td:nth-child(2), tbody td:nth-child(3), tbody td:nth-child(4) { text-align: left; }
    .star-btn { background: none; border: none; cursor: pointer; font-size: 15px;
                color: #8b949e; padding: 0; line-height: 1; }
    .star-btn.watched { color: #f0c040; }
    .ticker-cell { color: #58a6ff; font-weight: 600; }
    .type-badge { display: inline-block; padding: 2px 7px; border-radius: 10px;
                  font-size: 11px; background: #21262d; color: #8b949e; }
    .up   { color: #3fb950; }
    .down { color: #f85149; }
    .na   { color: #6e7681; }

    #load-more-wrap { text-align: center; padding: 16px; }
    #load-more { background: #21262d; border: 1px solid #30363d; border-radius: 6px;
                 color: #e1e4e8; padding: 8px 24px; font-size: 13px; cursor: pointer; }
    #load-more:hover { background: #30363d; }
    #load-more:disabled { opacity: 0.4; cursor: default; }
  </style>
</head>
<body>

<header>
  <a href="/">← 返回分析</a>
  <h1>台股 ETF 篩選器</h1>
  <button id="close-btn">收盤記錄</button>
</header>

<div id="tracking">
  <div id="tracking-header">
    <span id="tracking-title">今日自選追蹤</span>
    <span id="tracking-meta">
      <span class="status-dot" id="tracking-dot"></span>
      <span id="tracking-time">--:--:--</span>
    </span>
  </div>
  <div id="tracking-cards">
    <div id="tracking-empty">點擊下方表格的 ☆ 加入追蹤</div>
  </div>
</div>

<div class="toolbar">
  <input id="search-input" type="text" placeholder="搜尋代碼或名稱..." />
  <select id="type-select">
    <option value="">全部類型</option>
    <option value="寬基指數">寬基指數</option>
    <option value="高息型">高息型</option>
    <option value="產業型">產業型</option>
    <option value="債券型">債券型</option>
    <option value="槓桿反向">槓桿反向</option>
    <option value="ESG">ESG</option>
    <option value="海外指數">海外指數</option>
  </select>
  <button id="search-btn">搜尋</button>
</div>

<div id="status">載入中...</div>

<div class="table-wrap">
  <table>
    <thead>
      <tr>
        <th>★</th>
        <th data-key="ticker">代碼</th>
        <th data-key="name">名稱</th>
        <th data-key="type">類型</th>
        <th data-key="expense_ratio">費用率%</th>
        <th data-key="aum_b">AUM(億)</th>
        <th data-key="price">現價</th>
        <th data-key="change_pct">今日%</th>
        <th data-key="return_1m">1M%</th>
        <th data-key="return_3m">3M%</th>
        <th data-key="return_1y">1Y%</th>
        <th data-key="volatility_1y">波動率%</th>
        <th data-key="sharpe_1y">夏普</th>
      </tr>
    </thead>
    <tbody id="etf-body"></tbody>
  </table>
</div>

<div id="load-more-wrap" style="display:none">
  <button id="load-more">載入更多</button>
</div>

<script>
  // ── State ──────────────────────────────────────────────────────────────────
  const PAGE_SIZE = 50;
  let currentPage  = 1;
  let totalLoaded  = 0;
  let grandTotal   = 0;
  let allRows      = [];
  let sortKey      = null;
  let sortAsc      = true;
  let watchedSet   = new Set();   // tickers currently in watchlist

  const tbody      = document.getElementById('etf-body');
  const status     = document.getElementById('status');
  const loadMoreWrap = document.getElementById('load-more-wrap');
  const loadMoreBtn  = document.getElementById('load-more');

  // ── Utilities ──────────────────────────────────────────────────────────────
  function fmt(val, digits = 2) {
    if (val === null || val === undefined) return '<span class="na">—</span>';
    const n = parseFloat(val);
    const cls  = n > 0 ? 'up' : n < 0 ? 'down' : '';
    const sign = n > 0 ? '+' : '';
    return cls ? `<span class="${cls}">${sign}${n.toFixed(digits)}</span>` : n.toFixed(digits);
  }

  function fmtVol(v) {
    if (v == null) return '—';
    if (v >= 100_000_000) return (v / 100_000_000).toFixed(1) + '億';
    if (v >= 10_000)      return (v / 10_000).toFixed(0) + '萬';
    return v.toString();
  }

  // ── Tracking section ───────────────────────────────────────────────────────
  function renderTrackingCards(items) {
    const container = document.getElementById('tracking-cards');
    const empty     = document.getElementById('tracking-empty');

    if (!items || items.length === 0) {
      container.innerHTML = '';
      container.appendChild(empty);
      empty.style.display = 'block';
      return;
    }
    empty.style.display = 'none';
    container.innerHTML = '';

    items.forEach(item => {
      const up  = item.change_pct != null && item.change_pct >= 0;
      const cls = item.change_pct == null ? '' : (up ? 'up' : 'down');
      const sign = item.change_pct != null && item.change_pct > 0 ? '+' : '';

      const badges = [];
      if (item.is_52w_high) badges.push('<span style="color:#f0c040;font-size:10px">▲ 52W高</span>');
      if (item.is_52w_low)  badges.push('<span style="color:#f85149;font-size:10px">▼ 52W低</span>');

      const card = document.createElement('div');
      card.className = 'track-card';
      card.innerHTML = `
        <div class="tc-ticker">${item.ticker.replace('.TW','')}</div>
        <div class="tc-name">${item.name}</div>
        <div class="tc-price">${item.price != null ? item.price.toFixed(2) : '—'}</div>
        <div class="tc-change ${cls}">
          ${item.change_pct != null ? sign + item.change_pct.toFixed(2) + '%' : '—'}
          ${cls === 'up' ? '▲' : cls === 'down' ? '▼' : ''}
        </div>
        <div class="tc-vol">量: ${fmtVol(item.volume)}</div>
        ${badges.length ? '<div class="tc-badge">' + badges.join(' ') + '</div>' : ''}
      `;
      container.appendChild(card);
    });
  }

  async function refreshTracking() {
    const dot = document.getElementById('tracking-dot');
    try {
      const resp = await fetch('/etf/watchlist/live');
      const items = await resp.json();

      // Sync watchedSet with server state
      watchedSet = new Set(items.map(i => i.ticker));

      renderTrackingCards(items);

      const now = new Date();
      document.getElementById('tracking-time').textContent =
        now.toLocaleTimeString('zh-TW', {hour:'2-digit', minute:'2-digit', second:'2-digit'});
      dot.className = 'status-dot';
    } catch (e) {
      dot.className = 'status-dot err';
    }
  }

  async function toggleWatch(ticker, event) {
    event.stopPropagation();   // don't navigate to main analysis page
    try {
      await fetch('/etf/watchlist/toggle', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ticker}),
      });
      await refreshTracking();
      // Re-render star buttons to reflect new state
      document.querySelectorAll('[data-star]').forEach(btn => {
        const t = btn.dataset.star;
        btn.textContent = watchedSet.has(t) ? '★' : '☆';
        btn.className   = 'star-btn' + (watchedSet.has(t) ? ' watched' : '');
        btn.closest('tr').classList.toggle('watched', watchedSet.has(t));
      });
    } catch (e) {
      console.error('toggle failed:', e);
    }
  }

  // ── Table rendering ────────────────────────────────────────────────────────
  function renderRow(etf) {
    const isWatched = watchedSet.has(etf.ticker);
    const tr = document.createElement('tr');
    if (isWatched) tr.classList.add('watched');
    tr.innerHTML = `
      <td><button class="star-btn${isWatched ? ' watched' : ''}" data-star="${etf.ticker}">${isWatched ? '★' : '☆'}</button></td>
      <td class="ticker-cell">${etf.ticker.replace('.TW','')}</td>
      <td>${etf.name}</td>
      <td><span class="type-badge">${etf.type}</span></td>
      <td>${etf.expense_ratio != null ? etf.expense_ratio.toFixed(2) : '<span class="na">—</span>'}</td>
      <td>${etf.aum_b != null ? etf.aum_b.toFixed(1) : '<span class="na">—</span>'}</td>
      <td>${etf.price != null ? etf.price.toFixed(2) : '<span class="na">—</span>'}</td>
      <td>${fmt(etf.change_pct)}</td>
      <td>${fmt(etf.return_1m)}</td>
      <td>${fmt(etf.return_3m)}</td>
      <td>${fmt(etf.return_1y)}</td>
      <td>${fmt(etf.volatility_1y)}</td>
      <td>${fmt(etf.sharpe_1y)}</td>
    `;

    // Star button
    tr.querySelector('[data-star]').addEventListener('click', e => toggleWatch(etf.ticker, e));

    // Row click → main analysis
    tr.addEventListener('click', () => {
      window.location.href = `/?ticker=${etf.ticker}`;
    });

    return tr;
  }

  function appendRows(items) {
    items.forEach(etf => {
      allRows.push(etf);
      tbody.appendChild(renderRow(etf));
    });
  }

  function sortRows(key) {
    if (sortKey === key) { sortAsc = !sortAsc; }
    else { sortKey = key; sortAsc = true; }

    allRows.sort((a, b) => {
      const av = a[key], bv = b[key];
      if (av === null || av === undefined) return 1;
      if (bv === null || bv === undefined) return -1;
      if (typeof av === 'string') return sortAsc ? av.localeCompare(bv) : bv.localeCompare(av);
      return sortAsc ? av - bv : bv - av;
    });

    tbody.innerHTML = '';
    allRows.forEach(etf => tbody.appendChild(renderRow(etf)));

    document.querySelectorAll('thead th').forEach(th => {
      th.classList.remove('sort-asc', 'sort-desc');
      if (th.dataset.key === key) th.classList.add(sortAsc ? 'sort-asc' : 'sort-desc');
    });
  }

  async function fetchPage(page) {
    const search = document.getElementById('search-input').value.trim();
    const type   = document.getElementById('type-select').value;
    let url = `/etf/list?page=${page}&page_size=${PAGE_SIZE}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;
    if (type)   url += `&type=${encodeURIComponent(type)}`;

    status.textContent = '載入中...';
    loadMoreBtn.disabled = true;

    const resp = await fetch(url);
    const data = await resp.json();

    if (page === 1) {
      tbody.innerHTML = '';
      allRows = [];
      totalLoaded = 0;
      grandTotal  = data.total;
    }

    appendRows(data.items);
    totalLoaded += data.items.length;
    status.textContent = `共 ${grandTotal} 檔，已顯示 ${totalLoaded} 檔`;

    const hasMore = totalLoaded < grandTotal;
    loadMoreWrap.style.display = hasMore ? 'block' : 'none';
    loadMoreBtn.disabled = false;
  }

  function doSearch() { currentPage = 1; fetchPage(1); }

  // ── Event listeners ────────────────────────────────────────────────────────
  document.getElementById('search-btn').addEventListener('click', doSearch);
  document.getElementById('search-input').addEventListener('keydown', e => {
    if (e.key === 'Enter') doSearch();
  });
  loadMoreBtn.addEventListener('click', () => { currentPage++; fetchPage(currentPage); });
  document.querySelectorAll('thead th[data-key]').forEach(th => {
    th.addEventListener('click', () => sortRows(th.dataset.key));
  });
  document.getElementById('close-btn').addEventListener('click', async () => {
    document.getElementById('close-btn').textContent = '記錄中...';
    try {
      const resp = await fetch('/etf/close', { method: 'POST' });
      const data = await resp.json();
      alert(`收盤記錄完成：${data.date} 共 ${data.recorded} 檔`);
    } catch (e) {
      alert('記錄失敗：' + e.message);
    } finally {
      document.getElementById('close-btn').textContent = '收盤記錄';
    }
  });

  // ── Init ──────────────────────────────────────────────────────────────────
  refreshTracking();
  setInterval(refreshTracking, 30_000);
  fetchPage(1);
</script>
</body>
</html>
```

### Step 2: 手動驗證

啟動伺服器：
```bash
cd /Users/wutingkai/Desktop/ML/Stock && uvicorn api:app --reload
```

開啟 `http://localhost:8000/etf`，確認：
1. 頁面頂部顯示「今日自選追蹤」區塊，初始顯示提示文字
2. 篩選器表格每列最左側有 ☆ 圖示
3. 點擊 ☆ 後變成 ★（金色），追蹤區塊立即出現該 ETF 卡片
4. 卡片顯示現價、漲跌幅（含 ▲▼）、成交量
5. 30 秒後右上角更新時間自動刷新，狀態燈維持綠色
6. 點擊「收盤記錄」按鈕，彈出確認訊息
7. 點擊列其他位置仍然跳轉至主分析頁

### Step 3: Commit

```bash
cd /Users/wutingkai/Desktop/ML/Stock && git add frontend/etf.html && git commit -m "feat: etf.html - daily tracking section with 30s refresh and star watchlist"
```

---

## Task 4：最終驗證

### Step 1: 執行全測試

```bash
cd /Users/wutingkai/Desktop/ML/Stock && pytest tests/ -v
```

預期：全部 PASS

### Step 2: Commit（如有未提交變更）

```bash
cd /Users/wutingkai/Desktop/ML/Stock && git status
```

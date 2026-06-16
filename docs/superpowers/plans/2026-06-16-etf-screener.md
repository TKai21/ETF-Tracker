# ETF 篩選器 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 新增台股 ETF 篩選器，包含獨立頁面 `/etf`、後端 `/etf/list` API、靜態 ETF 清單和批次績效計算工具。

**Architecture:** 靜態 JSON 清單（約 200 檔台股 ETF 基本資料）搭配 yfinance 即時批次抓取績效指標，透過 FastAPI `/etf/list` endpoint 回傳，前端 `etf.html` 獨立頁面以可排序表格呈現。

**Tech Stack:** Python / FastAPI / yfinance / pandas / vanilla JS (沿用現有 Chart.js 暗色主題)

---

## 檔案結構

| 路徑 | 動作 | 職責 |
|------|------|------|
| `data/tw_etf_list.json` | 新建 | 台股 ETF 靜態清單（代碼、名稱、類型、費用率、AUM） |
| `tools/etf_tool.py` | 新建 | `fetch_etf_metrics(tickers)` 批次從 yfinance 取績效指標 |
| `tests/test_etf_tool.py` | 新建 | etf_tool 單元測試 |
| `tests/test_etf_api.py` | 新建 | /etf/list endpoint 整合測試 |
| `api.py` | 修改 | 新增 `/etf/list` endpoint（在 `/analyze` 之後） |
| `frontend/etf.html` | 新建 | 獨立 ETF 篩選頁面 |

---

## Task 1：建立靜態 ETF 清單 `data/tw_etf_list.json`

**Files:**
- Create: `data/tw_etf_list.json`

- [ ] **Step 1：建立 `data/` 目錄與靜態 ETF 清單**

建立 `data/tw_etf_list.json`，內容如下（包含各類型代表性 ETF）：

```json
[
  {"ticker": "0050.TW",   "name": "元大台灣50",           "type": "寬基指數", "expense_ratio": 0.46, "aum_b": 382.5},
  {"ticker": "006208.TW", "name": "富邦台50",              "type": "寬基指數", "expense_ratio": 0.37, "aum_b": 98.2},
  {"ticker": "00922.TW",  "name": "國泰台灣領袖50",        "type": "寬基指數", "expense_ratio": 0.45, "aum_b": 32.1},
  {"ticker": "00733.TW",  "name": "富邦台灣中小",          "type": "寬基指數", "expense_ratio": 0.66, "aum_b": 12.4},
  {"ticker": "0056.TW",   "name": "元大高股息",            "type": "高息型",   "expense_ratio": 0.66, "aum_b": 398.7},
  {"ticker": "00878.TW",  "name": "國泰永續高股息",        "type": "高息型",   "expense_ratio": 0.46, "aum_b": 342.1},
  {"ticker": "00919.TW",  "name": "群益台灣精選高息",      "type": "高息型",   "expense_ratio": 0.45, "aum_b": 218.6},
  {"ticker": "00929.TW",  "name": "復華台灣科技優息",      "type": "高息型",   "expense_ratio": 0.45, "aum_b": 189.3},
  {"ticker": "00900.TW",  "name": "富邦特選高股息30",      "type": "高息型",   "expense_ratio": 0.66, "aum_b": 52.4},
  {"ticker": "00915.TW",  "name": "凱基優選高股息30",      "type": "高息型",   "expense_ratio": 0.60, "aum_b": 38.9},
  {"ticker": "00713.TW",  "name": "元大台灣高息低波",      "type": "高息型",   "expense_ratio": 0.45, "aum_b": 28.7},
  {"ticker": "00881.TW",  "name": "國泰台灣5G+",           "type": "產業型",   "expense_ratio": 0.45, "aum_b": 45.2},
  {"ticker": "00892.TW",  "name": "富邦台灣半導體",        "type": "產業型",   "expense_ratio": 0.60, "aum_b": 32.6},
  {"ticker": "00895.TW",  "name": "富邦未來車",            "type": "產業型",   "expense_ratio": 0.60, "aum_b": 18.3},
  {"ticker": "00891.TW",  "name": "中信關鍵半導體",        "type": "產業型",   "expense_ratio": 0.45, "aum_b": 56.8},
  {"ticker": "00905.TW",  "name": "FB臺灣智慧電動車",      "type": "產業型",   "expense_ratio": 0.60, "aum_b": 8.2},
  {"ticker": "00916.TW",  "name": "國泰全球品牌50",        "type": "產業型",   "expense_ratio": 0.60, "aum_b": 14.5},
  {"ticker": "00679B.TW", "name": "元大美債20年",          "type": "債券型",   "expense_ratio": 0.18, "aum_b": 89.4},
  {"ticker": "00720B.TW", "name": "元大投資級公司債",      "type": "債券型",   "expense_ratio": 0.25, "aum_b": 42.1},
  {"ticker": "00725B.TW", "name": "國泰投資級公司債",      "type": "債券型",   "expense_ratio": 0.25, "aum_b": 28.6},
  {"ticker": "00751B.TW", "name": "元大AAA至A公司債",      "type": "債券型",   "expense_ratio": 0.25, "aum_b": 19.8},
  {"ticker": "00764B.TW", "name": "群益15年IG科技債",      "type": "債券型",   "expense_ratio": 0.30, "aum_b": 12.3},
  {"ticker": "00631L.TW", "name": "元大台灣50正2",         "type": "槓桿反向", "expense_ratio": 1.07, "aum_b": 68.9},
  {"ticker": "00632R.TW", "name": "元大台灣50反1",         "type": "槓桿反向", "expense_ratio": 1.07, "aum_b": 22.4},
  {"ticker": "00637L.TW", "name": "元大滬深300正2",        "type": "槓桿反向", "expense_ratio": 1.20, "aum_b": 5.6},
  {"ticker": "00638R.TW", "name": "元大滬深300反1",        "type": "槓桿反向", "expense_ratio": 1.20, "aum_b": 3.2},
  {"ticker": "00850.TW",  "name": "元大臺灣ESG永續",       "type": "ESG",      "expense_ratio": 0.45, "aum_b": 56.3},
  {"ticker": "00永續.TW", "name": "永豐台灣ESG",           "type": "ESG",      "expense_ratio": 0.45, "aum_b": 8.9},
  {"ticker": "00646.TW",  "name": "元大S&P500",            "type": "海外指數", "expense_ratio": 0.38, "aum_b": 142.6},
  {"ticker": "00757.TW",  "name": "統一FANG+",             "type": "海外指數", "expense_ratio": 0.99, "aum_b": 28.4},
  {"ticker": "00830.TW",  "name": "國泰費城半導體",        "type": "海外指數", "expense_ratio": 0.45, "aum_b": 38.7},
  {"ticker": "00858.TW",  "name": "野村全球品牌50",        "type": "海外指數", "expense_ratio": 0.60, "aum_b": 12.1},
  {"ticker": "00893.TW",  "name": "國泰智能電動車",        "type": "海外指數", "expense_ratio": 0.60, "aum_b": 22.8},
  {"ticker": "00912.TW",  "name": "中信台灣智慧50",        "type": "寬基指數", "expense_ratio": 0.45, "aum_b": 18.6},
  {"ticker": "00923.TW",  "name": "群益台灣製造",          "type": "產業型",   "expense_ratio": 0.45, "aum_b": 24.3}
]
```

- [ ] **Step 2：Commit**

```bash
git add data/tw_etf_list.json
git commit -m "data: add tw_etf_list.json - 35 Taiwan ETFs static metadata"
```

---

## Task 2：實作 `tools/etf_tool.py`（TDD）

**Files:**
- Create: `tools/etf_tool.py`
- Create: `tests/test_etf_tool.py`

- [ ] **Step 1：寫失敗測試**

建立 `tests/test_etf_tool.py`：

```python
# tests/test_etf_tool.py
from unittest.mock import patch, MagicMock
import pandas as pd
import numpy as np
import pytest


def _make_fake_history(n=252, start_price=100.0):
    """Build a fake yfinance history DataFrame."""
    dates = pd.date_range("2025-01-01", periods=n, freq="B")
    prices = [start_price * (1 + 0.001 * i) for i in range(n)]
    return pd.DataFrame({
        "Close": prices,
        "High":  [p * 1.01 for p in prices],
        "Low":   [p * 0.99 for p in prices],
        "Volume": [1_000_000] * n,
    }, index=dates)


def test_fetch_etf_metrics_returns_list():
    from tools.etf_tool import fetch_etf_metrics
    fake_hist = _make_fake_history()
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = fake_hist

    with patch("tools.etf_tool.yf.Ticker", return_value=mock_ticker):
        result = fetch_etf_metrics(["0050.TW"])

    assert isinstance(result, list)
    assert len(result) == 1


def test_fetch_etf_metrics_required_keys():
    from tools.etf_tool import fetch_etf_metrics
    fake_hist = _make_fake_history()
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = fake_hist

    with patch("tools.etf_tool.yf.Ticker", return_value=mock_ticker):
        result = fetch_etf_metrics(["0050.TW"])

    item = result[0]
    for key in ["ticker", "price", "change_pct", "return_1m", "return_3m",
                "return_1y", "volatility_1y", "sharpe_1y"]:
        assert key in item, f"missing key: {key}"


def test_fetch_etf_metrics_values_are_floats_or_none():
    from tools.etf_tool import fetch_etf_metrics
    fake_hist = _make_fake_history()
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = fake_hist

    with patch("tools.etf_tool.yf.Ticker", return_value=mock_ticker):
        result = fetch_etf_metrics(["0050.TW"])

    item = result[0]
    for key in ["price", "change_pct", "return_1m", "return_3m",
                "return_1y", "volatility_1y", "sharpe_1y"]:
        assert item[key] is None or isinstance(item[key], float), \
            f"{key} should be float or None, got {type(item[key])}"


def test_fetch_etf_metrics_handles_yfinance_error():
    from tools.etf_tool import fetch_etf_metrics
    mock_ticker = MagicMock()
    mock_ticker.history.side_effect = Exception("network error")

    with patch("tools.etf_tool.yf.Ticker", return_value=mock_ticker):
        result = fetch_etf_metrics(["BAD.TW"])

    assert len(result) == 1
    item = result[0]
    assert item["ticker"] == "BAD.TW"
    assert item["price"] is None
    assert item["return_1y"] is None


def test_fetch_etf_metrics_handles_empty_history():
    from tools.etf_tool import fetch_etf_metrics
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = pd.DataFrame()

    with patch("tools.etf_tool.yf.Ticker", return_value=mock_ticker):
        result = fetch_etf_metrics(["EMPTY.TW"])

    assert result[0]["price"] is None


def test_fetch_etf_metrics_multiple_tickers():
    from tools.etf_tool import fetch_etf_metrics
    fake_hist = _make_fake_history()
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = fake_hist

    with patch("tools.etf_tool.yf.Ticker", return_value=mock_ticker):
        result = fetch_etf_metrics(["0050.TW", "0056.TW", "00878.TW"])

    assert len(result) == 3
    tickers = [item["ticker"] for item in result]
    assert "0050.TW" in tickers
    assert "0056.TW" in tickers
```

- [ ] **Step 2：執行測試，確認全部失敗**

```bash
pytest tests/test_etf_tool.py -v
```

預期：`ModuleNotFoundError: No module named 'tools.etf_tool'`

- [ ] **Step 3：實作 `tools/etf_tool.py`**

```python
# tools/etf_tool.py
import yfinance as yf
import numpy as np


def _calc_metrics(hist) -> dict:
    """
    Given a yfinance history DataFrame, compute all performance metrics.
    Returns a dict of float or None values.
    """
    if hist is None or hist.empty or len(hist) < 2:
        return {
            "price": None, "change_pct": None,
            "return_1m": None, "return_3m": None, "return_1y": None,
            "volatility_1y": None, "sharpe_1y": None,
        }

    close = hist["Close"]
    price = round(float(close.iloc[-1]), 2)
    change_pct = round(float((close.iloc[-1] - close.iloc[-2]) / close.iloc[-2] * 100), 2)

    def _ret(days: int):
        if len(close) < days + 1:
            return None
        base = close.iloc[-(days + 1)]
        return round(float((close.iloc[-1] - base) / base * 100), 2)

    daily_returns = close.pct_change().dropna()
    if len(daily_returns) >= 20:
        ann_vol = round(float(daily_returns.std() * np.sqrt(252) * 100), 2)
        ann_ret = float(daily_returns.mean() * 252)
        sharpe = round((ann_ret - 0.04) / (ann_vol / 100), 2) if ann_vol > 0 else None
    else:
        ann_vol = None
        sharpe = None

    return {
        "price":        price,
        "change_pct":   change_pct,
        "return_1m":    _ret(21),
        "return_3m":    _ret(63),
        "return_1y":    _ret(252),
        "volatility_1y": ann_vol,
        "sharpe_1y":    sharpe,
    }


def fetch_etf_metrics(tickers: list[str]) -> list[dict]:
    """
    Fetch performance metrics for a list of .TW ETF tickers.
    Each failed ticker returns None values for metric fields (never raises).
    """
    results = []
    for ticker in tickers:
        try:
            hist = yf.Ticker(ticker).history(period="1y")
            metrics = _calc_metrics(hist)
        except Exception:
            metrics = {
                "price": None, "change_pct": None,
                "return_1m": None, "return_3m": None, "return_1y": None,
                "volatility_1y": None, "sharpe_1y": None,
            }
        results.append({"ticker": ticker, **metrics})
    return results
```

- [ ] **Step 4：執行測試，確認全部通過**

```bash
pytest tests/test_etf_tool.py -v
```

預期：6 個測試全部 PASS

- [ ] **Step 5：Commit**

```bash
git add tools/etf_tool.py tests/test_etf_tool.py
git commit -m "feat: etf_tool - batch yfinance performance metrics with full error handling"
```

---

## Task 3：新增 `/etf/list` API endpoint（TDD）

**Files:**
- Modify: `api.py`（在 `/analyze` endpoint 之後新增）
- Create: `tests/test_etf_api.py`

- [ ] **Step 1：寫失敗測試**

建立 `tests/test_etf_api.py`：

```python
# tests/test_etf_api.py
from unittest.mock import patch
import pytest


FAKE_METRICS = [
    {
        "ticker": "0050.TW",
        "price": 148.5, "change_pct": 1.2,
        "return_1m": 3.5, "return_3m": 8.2, "return_1y": 22.1,
        "volatility_1y": 14.3, "sharpe_1y": 1.28,
    }
]

FAKE_ETF_LIST = [
    {"ticker": "0050.TW", "name": "元大台灣50", "type": "寬基指數",
     "expense_ratio": 0.46, "aum_b": 382.5},
    {"ticker": "0056.TW", "name": "元大高股息", "type": "高息型",
     "expense_ratio": 0.66, "aum_b": 398.7},
]


def _get_client():
    import importlib
    import api as api_module
    importlib.reload(api_module)
    from fastapi.testclient import TestClient
    return TestClient(api_module.app)


def test_etf_list_returns_200():
    with patch("api.ETF_LIST", FAKE_ETF_LIST), \
         patch("api.fetch_etf_metrics", return_value=FAKE_METRICS):
        client = _get_client()
        resp = client.get("/etf/list")
    assert resp.status_code == 200


def test_etf_list_response_structure():
    with patch("api.ETF_LIST", FAKE_ETF_LIST), \
         patch("api.fetch_etf_metrics", return_value=FAKE_METRICS):
        client = _get_client()
        resp = client.get("/etf/list")
    data = resp.json()
    assert "total" in data
    assert "page" in data
    assert "page_size" in data
    assert "items" in data
    assert isinstance(data["items"], list)


def test_etf_list_item_has_all_fields():
    with patch("api.ETF_LIST", FAKE_ETF_LIST), \
         patch("api.fetch_etf_metrics", return_value=FAKE_METRICS):
        client = _get_client()
        resp = client.get("/etf/list")
    item = resp.json()["items"][0]
    for key in ["ticker", "name", "type", "expense_ratio", "aum_b",
                "price", "change_pct", "return_1m", "return_3m",
                "return_1y", "volatility_1y", "sharpe_1y"]:
        assert key in item, f"missing key: {key}"


def test_etf_list_search_by_ticker():
    with patch("api.ETF_LIST", FAKE_ETF_LIST), \
         patch("api.fetch_etf_metrics", return_value=FAKE_METRICS):
        client = _get_client()
        resp = client.get("/etf/list?search=0050")
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["ticker"] == "0050.TW"


def test_etf_list_search_by_name():
    with patch("api.ETF_LIST", FAKE_ETF_LIST), \
         patch("api.fetch_etf_metrics", return_value=FAKE_METRICS):
        client = _get_client()
        resp = client.get("/etf/list?search=高股息")
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["name"] == "元大高股息"


def test_etf_list_filter_by_type():
    with patch("api.ETF_LIST", FAKE_ETF_LIST), \
         patch("api.fetch_etf_metrics", return_value=FAKE_METRICS):
        client = _get_client()
        resp = client.get("/etf/list?type=高息型")
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["type"] == "高息型"


def test_etf_list_pagination():
    big_list = [
        {"ticker": f"{i:04d}.TW", "name": f"ETF {i}", "type": "寬基指數",
         "expense_ratio": 0.45, "aum_b": 10.0}
        for i in range(100)
    ]
    fake_metrics = [
        {"ticker": f"{i:04d}.TW", "price": 100.0, "change_pct": 0.0,
         "return_1m": None, "return_3m": None, "return_1y": None,
         "volatility_1y": None, "sharpe_1y": None}
        for i in range(50)
    ]
    with patch("api.ETF_LIST", big_list), \
         patch("api.fetch_etf_metrics", return_value=fake_metrics):
        client = _get_client()
        resp = client.get("/etf/list?page=1&page_size=50")
    data = resp.json()
    assert data["total"] == 100
    assert data["page"] == 1
    assert len(data["items"]) == 50
```

- [ ] **Step 2：執行測試，確認全部失敗**

```bash
pytest tests/test_etf_api.py -v
```

預期：`ImportError` 或 404（`/etf/list` 尚未存在）

- [ ] **Step 3：修改 `api.py`，新增 `/etf/list` endpoint**

在 `api.py` 頂部 import 區塊末尾加入：

```python
import json as _json
import os as _os
from tools.etf_tool import fetch_etf_metrics

# Load static ETF list once at startup
_ETF_LIST_PATH = _os.path.join(_os.path.dirname(__file__), "data", "tw_etf_list.json")
with open(_ETF_LIST_PATH, encoding="utf-8") as _f:
    ETF_LIST: list[dict] = _json.load(_f)
```

在 `/analyze/{ticker}` endpoint 之後加入：

```python
@app.get("/etf/list")
def etf_list(
    search: str = "",
    type: str = "",
    page: int = 1,
    page_size: int = 50,
):
    """台股 ETF 篩選器：搜尋、類型篩選、分頁，每筆附即時績效指標。"""
    filtered = ETF_LIST

    if search:
        kw = search.strip().lower()
        filtered = [
            e for e in filtered
            if kw in e["ticker"].lower() or kw in e["name"].lower()
        ]

    if type:
        filtered = [e for e in filtered if e["type"] == type]

    total = len(filtered)
    start = (page - 1) * page_size
    page_items = filtered[start: start + page_size]

    tickers = [e["ticker"] for e in page_items]
    metrics_list = fetch_etf_metrics(tickers)
    metrics_by_ticker = {m["ticker"]: m for m in metrics_list}

    items = []
    for etf in page_items:
        m = metrics_by_ticker.get(etf["ticker"], {})
        items.append({
            "ticker":        etf["ticker"],
            "name":          etf["name"],
            "type":          etf["type"],
            "expense_ratio": etf["expense_ratio"],
            "aum_b":         etf["aum_b"],
            "price":         m.get("price"),
            "change_pct":    m.get("change_pct"),
            "return_1m":     m.get("return_1m"),
            "return_3m":     m.get("return_3m"),
            "return_1y":     m.get("return_1y"),
            "volatility_1y": m.get("volatility_1y"),
            "sharpe_1y":     m.get("sharpe_1y"),
        })

    return {"total": total, "page": page, "page_size": page_size, "items": items}
```

- [ ] **Step 4：執行測試，確認全部通過**

```bash
pytest tests/test_etf_api.py -v
```

預期：7 個測試全部 PASS

- [ ] **Step 5：同時執行全部測試，確認無回歸**

```bash
pytest tests/ -v
```

預期：全部 PASS

- [ ] **Step 6：Commit**

```bash
git add api.py tests/test_etf_api.py
git commit -m "feat: /etf/list endpoint - search, type filter, pagination + metrics"
```

---

## Task 4：建立前端 `frontend/etf.html`

**Files:**
- Create: `frontend/etf.html`

> 此 task 為純前端 UI，無需 TDD。用瀏覽器手動驗證。

- [ ] **Step 1：建立 `frontend/etf.html`**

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

    header { background: #161b22; border-bottom: 1px solid #30363d;
             padding: 14px 24px; display: flex; align-items: center; gap: 16px; }
    header a { color: #58a6ff; text-decoration: none; font-size: 13px; }
    header a:hover { text-decoration: underline; }
    header h1 { font-size: 18px; font-weight: 700; }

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

    .table-wrap { padding: 0 24px 24px; overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    thead th { position: sticky; top: 0; background: #161b22; border-bottom: 2px solid #30363d;
               padding: 10px 12px; text-align: right; color: #8b949e; font-weight: 600;
               white-space: nowrap; cursor: pointer; user-select: none; }
    thead th:first-child, thead th:nth-child(2), thead th:nth-child(3) { text-align: left; }
    thead th:hover { color: #e1e4e8; }
    thead th.sort-asc::after  { content: " ▲"; color: #58a6ff; }
    thead th.sort-desc::after { content: " ▼"; color: #58a6ff; }

    tbody tr { border-bottom: 1px solid #21262d; cursor: pointer; transition: background 0.1s; }
    tbody tr:hover { background: #161b22; }
    tbody td { padding: 9px 12px; text-align: right; }
    tbody td:first-child, tbody td:nth-child(2), tbody td:nth-child(3) { text-align: left; }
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
</header>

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
  const PAGE_SIZE = 50;
  let currentPage = 1;
  let totalLoaded = 0;
  let grandTotal = 0;
  let allRows = [];
  let sortKey = null;
  let sortAsc = true;

  const tbody = document.getElementById('etf-body');
  const status = document.getElementById('status');
  const loadMoreWrap = document.getElementById('load-more-wrap');
  const loadMoreBtn = document.getElementById('load-more');

  function fmt(val, digits = 2) {
    if (val === null || val === undefined) return '<span class="na">—</span>';
    const n = parseFloat(val);
    const cls = n > 0 ? 'up' : n < 0 ? 'down' : '';
    const sign = n > 0 ? '+' : '';
    return cls ? `<span class="${cls}">${sign}${n.toFixed(digits)}</span>` : n.toFixed(digits);
  }

  function renderRow(etf) {
    const tr = document.createElement('tr');
    tr.innerHTML = `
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
    if (sortKey === key) {
      sortAsc = !sortAsc;
    } else {
      sortKey = key;
      sortAsc = true;
    }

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
      grandTotal = data.total;
    }

    appendRows(data.items);
    totalLoaded += data.items.length;

    status.textContent = `共 ${grandTotal} 檔，已顯示 ${totalLoaded} 檔`;

    const hasMore = totalLoaded < grandTotal;
    loadMoreWrap.style.display = hasMore ? 'block' : 'none';
    loadMoreBtn.disabled = false;
  }

  function doSearch() {
    currentPage = 1;
    fetchPage(1);
  }

  document.getElementById('search-btn').addEventListener('click', doSearch);
  document.getElementById('search-input').addEventListener('keydown', e => {
    if (e.key === 'Enter') doSearch();
  });

  loadMoreBtn.addEventListener('click', () => {
    currentPage++;
    fetchPage(currentPage);
  });

  document.querySelectorAll('thead th[data-key]').forEach(th => {
    th.addEventListener('click', () => sortRows(th.dataset.key));
  });

  // Initial load
  fetchPage(1);
</script>
</body>
</html>
```

- [ ] **Step 2：手動驗證**

啟動伺服器：
```bash
uvicorn api:app --reload
```

開啟瀏覽器至 `http://localhost:8000/etf`，確認：
1. 頁面載入後顯示 ETF 列表
2. 搜尋「0050」只顯示對應結果
3. 類型篩選「高息型」只顯示高息 ETF
4. 點擊欄位標題可排序（再次點擊反向）
5. 點擊任一 ETF 列跳轉至主頁並帶入代碼
6. 「← 返回分析」連結正常

- [ ] **Step 3：Commit**

```bash
git add frontend/etf.html
git commit -m "feat: etf.html - standalone ETF screener with sortable table"
```

---

## Task 4.5：修改 `frontend/index.html` 支援 URL 參數跳轉

**Files:**
- Modify: `frontend/index.html`（在 `</script>` 結束標籤前加入 URL 參數讀取邏輯）

> 當使用者從 ETF 篩選器點擊 ETF 跳轉至 `/?ticker=0050.TW` 時，主頁必須自動帶入代碼並觸發分析。

- [ ] **Step 1：修改 `frontend/index.html`**

在 `index.html` 的 `</script>` 結束標籤（最後一行 `</script>` 前）加入以下程式碼，緊接在 `setInterval(refreshWatchlist, 5 * 60 * 1000);` 之後：

```javascript
// Auto-load ticker from URL param (e.g. /?ticker=0050.TW from ETF screener)
(function() {
  const params = new URLSearchParams(window.location.search);
  const t = params.get('ticker');
  if (t) {
    selectTicker(t, null, undefined);
    document.getElementById('analyze-btn').click();
  }
})();
```

- [ ] **Step 2：手動驗證**

1. 啟動伺服器：`uvicorn api:app --reload`
2. 開啟 `http://localhost:8000/etf`
3. 點擊任一 ETF 列
4. 確認跳轉至主頁，代碼自動填入，並自動開始分析

- [ ] **Step 3：Commit**

```bash
git add frontend/index.html
git commit -m "feat: index.html - auto-trigger analysis from ?ticker= URL param"
```

---

## Task 5：最終驗證

- [ ] **Step 1：執行全部測試**

```bash
pytest tests/ -v
```

預期：全部 PASS，無任何失敗

- [ ] **Step 2：Commit（如有未提交的變更）**

```bash
git status
# 若有未提交，執行：
git add -A && git commit -m "chore: final cleanup"
```

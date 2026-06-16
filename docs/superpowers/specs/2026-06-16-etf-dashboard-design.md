# ETF 主動型追蹤儀表板設計文件

**日期：** 2026-06-16
**範圍：** 新增獨立頁面 `/etf/dashboard`，顯示自選 ETF 的即時追蹤儀表板，每 30 秒自動刷新

---

## 目標

1. 使用者在 `/etf/dashboard` 看到所有自選 ETF 的即時狀態總覽
2. KPI 摘要卡（追蹤數、漲跌家數、總成交量）
3. 詳細表格（每檔 ETF 的當日狀態、價格、漲跌、成交量）
4. 近 5 日漲跌幅折線圖 + 成交量長條圖
5. 每 30 秒自動刷新

---

## 架構

```
frontend/etf-dashboard.html（新建）
  │
  └─ 每 30 秒 GET /etf/dashboard/data → 全部重繪

api.py（修改）
  ├─ GET /etf/dashboard        → 回傳 etf-dashboard.html
  └─ GET /etf/dashboard/data   → 回傳儀表板所有資料

tools/dashboard_tool.py（新建）
  ├─ get_market_status()       → "即時" | "上一交易日" | "休市"
  └─ get_dashboard_data(tickers, etf_name_map) → 完整資料 dict

frontend/etf.html（修改）
  └─ 頁頭加「儀表板 →」連結
```

---

## 新增 / 修改檔案

| 檔案 | 動作 | 說明 |
|------|------|------|
| `tools/dashboard_tool.py` | 新建 | 市場狀態判斷 + 資料聚合 |
| `tests/test_dashboard_tool.py` | 新建 | dashboard_tool 單元測試 |
| `tests/test_dashboard_api.py` | 新建 | 兩個 endpoint 整合測試 |
| `api.py` | 修改 | 新增 `GET /etf/dashboard` 和 `GET /etf/dashboard/data` |
| `frontend/etf-dashboard.html` | 新建 | 完整儀表板頁面 |
| `frontend/etf.html` | 修改 | 頁頭新增儀表板連結 |

---

## 資料結構

### `GET /etf/dashboard/data` 回傳

```json
{
  "date": "2026-06-16",
  "market_status": "上一交易日",
  "last_trade_date": "2026-06-13",
  "summary": {
    "count": 6,
    "up": 4,
    "down": 2,
    "total_volume_b": 3.87
  },
  "items": [
    {
      "ticker": "0050.TW",
      "name": "元大台灣50",
      "status": "上一交易日",
      "price": 105.25,
      "change": 0.48,
      "change_pct": 0.46,
      "volume": 36538293,
      "data_date": "06/13"
    }
  ],
  "history": {
    "dates": ["06/09", "06/10", "06/11", "06/12", "06/13"],
    "series": [
      {
        "ticker": "0050",
        "values": [0.12, -0.30, 0.50, 0.70, 1.00]
      }
    ]
  }
}
```

- `history.series[].values`：各日相對於 5 日前收盤的累積漲跌幅%（不是日漲跌，是相對第一天的累積變化）
- 自選清單為空時：`summary.count = 0`，`items = []`，`history.series = []`

---

## API 設計

### `GET /etf/dashboard`

回傳 `FileResponse("frontend/etf-dashboard.html")`。

---

### `GET /etf/dashboard/data`

**流程：**
1. 讀取 `watchlist.json` 取得自選清單
2. 呼叫 `get_dashboard_data(tickers, etf_name_map)` 取得全部資料
3. 直接回傳 dict

自選清單為空時，直接回傳空結構，不報錯。

---

## `tools/dashboard_tool.py` 設計

### `get_market_status() -> dict`

```python
def get_market_status() -> dict:
    """
    回傳 {"status": str, "last_trade_date": str}
    status: "即時" | "上一交易日" | "休市"
    """
```

**邏輯：**
1. 用 yfinance 抓 `0050.TW` 最近 5 個交易日資料（`period="5d"`）
2. 取最後一筆的日期 `last_trade_date`
3. 若 `last_trade_date == today` → `"即時"`
4. 若 `last_trade_date == today - 1 工作日` 或更早 → `"上一交易日"`
5. 若 yfinance 回傳空資料 → `"休市"`

實作簡化：只比對 `last_trade_date` 是否等於今日（`date.today()`），等於則「即時」，否則「上一交易日」。不做複雜工作日計算。

---

### `get_dashboard_data(tickers, etf_name_map) -> dict`

```python
def get_dashboard_data(tickers: list[str], etf_name_map: dict[str, str]) -> dict:
    """
    回傳完整儀表板資料。tickers 為空時回傳空結構。
    Never raises。
    """
```

**流程：**
1. 若 `tickers` 為空，回傳空結構
2. 取市場狀態（呼叫 `get_market_status()`）
3. 對每個 ticker 用 `yf.Ticker(t).history(period="10d")` 取最近 10 個交易日（確保有 5 個）
4. 從最後一筆取 price、change、change_pct、volume、data_date
5. 計算 summary（count、up/down 家數、total_volume_b）
6. 計算 history：取最後 5 個交易日，以第一天收盤為基準，算每日累積漲跌幅%
7. 各 ticker 資料抓取失敗時，items 中該筆的 price 等欄位設為 null，不中斷其他 ticker

---

## 前端設計（`frontend/etf-dashboard.html`）

### Layout

```
┌──────────────────────────────────────────────────────────────────┐
│  山 主動型 ETF 追蹤儀表板      2026/06/16 · 今日非交易日  [上一交易日 06/13] │
├────────────┬──────────────────┬──────────────────────────────────┤
│ 追蹤 ETF 數 │  今日漲跌家數      │  總成交量 (億)                    │
│     6      │  4個↑  2個↓       │      3.87                        │
├────────────┴──────────────────┴──────────────────────────────────┤
│ 代號  名稱     狀態        收盤價  漲跌   漲跌幅   成交量   資料日期  │
│ 0050  元大台灣50  [上一交易日]  105.25  +0.48  +0.46%  3653萬  06/13  │
│ ...                                                               │
├───────────────────────────┬──────────────────────────────────────┤
│  近 5 日漲跌幅 (%)          │  成交量分佈                           │
│  折線圖（各 ETF 不同顏色）    │  長條圖（各 ETF 成交量）              │
└───────────────────────────┴──────────────────────────────────────┘
  [上次更新: 14:32:05  ● 綠/紅]
```

### 顏色規則

- 漲跌幅 > 0：`#3fb950`（綠）
- 漲跌幅 < 0：`#f85149`（紅）
- 狀態 badge：「即時」藍色、「上一交易日」灰色、「休市」橙色

### 自選清單為空

顯示提示：「尚未加入任何 ETF，請至 ETF 篩選器點擊 ☆ 加入追蹤」（附連結）

### 圖表

- **折線圖**：X 軸為日期（5 天），Y 軸為累積漲跌幅%，每條線代表一檔 ETF，顏色自動分配
- **長條圖**：X 軸為 ETF 代號，Y 軸為成交量（萬張），各 bar 不同顏色

使用 CDN 引入 Chart.js（`https://cdn.jsdelivr.net/npm/chart.js`）

### 刷新機制

- 頁面載入時立即 fetch 一次
- `setInterval` 每 30 秒重打 `/etf/dashboard/data`，全部重繪

---

## 導航連結

- `frontend/etf.html` 頁頭：右側加「儀表板 →」連結（href="/etf/dashboard"）
- `frontend/etf-dashboard.html` 頁頭：左側「← 篩選器」連結（href="/etf"）

---

## 錯誤處理

| 情境 | 處理方式 |
|------|----------|
| yfinance 單一 ticker 抓取失敗 | 該欄位設為 null，卡片顯示「—」，不中斷其他 |
| 自選清單為空 | 回傳空結構，前端顯示引導提示 |
| 30 秒刷新失敗 | 右下角狀態燈變紅，保留上次資料，下次成功後自動恢復 |

---

## 不在本次範圍

- 追蹤誤差（tracking error）欄位
- 通知功能
- 歷史圖表（超過 5 日）
- 成交量異常偵測

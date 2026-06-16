# ETF 每日動態追蹤設計文件

**日期：** 2026-06-16
**範圍：** 在現有 `/etf` 篩選頁頂部加入「今日自選追蹤」區塊，支援盤中 30 秒自動刷新、使用者自選清單、收盤後歷史記錄

---

## 目標

1. 使用者可在 ETF 篩選器表格中勾選自選 ETF
2. 頁面頂部顯示自選 ETF 的即時卡片，每 30 秒自動更新
3. 收盤後手動觸發記錄當日數據到本地 JSON 歷史檔

---

## 架構

```
frontend/etf.html（修改現有頁面）
  │
  ├─ 頂部「今日動態」區塊（新增）
  │    ├─ 每 30 秒 GET /etf/watchlist/live  → 即時價格 + 漲跌
  │    └─ 點擊 ★/☆  POST /etf/watchlist/toggle
  │
  └─ 下方篩選器表格（現有，最左側加 ★/☆ 欄）

api.py（新增 3 個 endpoint）
  ├─ GET  /etf/watchlist/live   → 自選 ETF 即時數據
  ├─ POST /etf/watchlist/toggle → 新增/移除自選 ETF
  └─ POST /etf/close            → 收盤後寫入歷史

data/
  ├─ watchlist.json             → 自選清單
  └─ etf_history.json           → 收盤歷史記錄
```

---

## 新增 / 修改檔案

| 檔案 | 動作 | 說明 |
|------|------|------|
| `data/watchlist.json` | 新建 | 自選 ETF 代碼清單 |
| `data/etf_history.json` | 新建 | 收盤歷史記錄 |
| `api.py` | 修改 | 新增 3 個 endpoint |
| `frontend/etf.html` | 修改 | 新增動態區塊 + 表格 ★/☆ 欄 |

---

## 資料結構

### `data/watchlist.json`
```json
["0050.TW", "0056.TW", "00878.TW"]
```
初始為空陣列 `[]`。

### `data/etf_history.json`
```json
[
  {"date": "2026-06-16", "ticker": "0050.TW", "name": "元大台灣50",
   "close": 105.25, "change_pct": 0.48, "volume": 12340000},
  {"date": "2026-06-16", "ticker": "0056.TW", "name": "元大高股息",
   "close": 51.60, "change_pct": 1.98, "volume": 8920000}
]
```
每次呼叫 `/etf/close` 將當日自選 ETF 數據附加至此檔。同一天重複呼叫會覆蓋當天的紀錄（以 date + ticker 為唯一鍵）。

---

## API 設計

### `GET /etf/watchlist/live`

從 `watchlist.json` 讀取自選清單，批次用 yfinance 取即時數據。

**回傳（陣列）：**
```json
[
  {
    "ticker": "0050.TW",
    "name": "元大台灣50",
    "price": 105.25,
    "change_pct": 0.48,
    "volume": 12340000,
    "is_52w_high": false,
    "is_52w_low": false
  }
]
```

`is_52w_high` / `is_52w_low`：當日最高價是否突破 52 週高點 / 當日最低價是否跌破 52 週低點（用 yfinance `period="1y"` 計算）。

自選清單為空時回傳 `[]`，不報錯。

---

### `POST /etf/watchlist/toggle`

**Request body：**
```json
{"ticker": "0050.TW"}
```

**行為：**
- ticker 不在清單 → 新增 → `{"action": "added", "ticker": "0050.TW", "watchlist": [...]}`
- ticker 已在清單 → 移除 → `{"action": "removed", "ticker": "0050.TW", "watchlist": [...]}`

以原子方式讀寫 `watchlist.json`（讀取 → 修改 → 寫回）。

---

### `POST /etf/close`

**行為：**
1. 讀取 `watchlist.json` 取得自選清單
2. 用 yfinance 取每檔的當日收盤數據（close、change_pct、volume）
3. 讀取 `etf_history.json`，移除同一 date+ticker 的舊紀錄（防止重複）
4. 附加新紀錄，寫回 `etf_history.json`
5. 回傳 `{"recorded": N, "date": "2026-06-16"}`

自選清單為空時回傳 `{"recorded": 0, "date": "..."}`，不報錯。

---

## 前端設計（`frontend/etf.html` 修改）

### 新增「今日動態」區塊（插入在 toolbar 之前）

```
┌─────────────────────────────────────────────────────┐
│  今日自選追蹤                  更新: 14:32:05  ●    │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐            │
│  │ 0050     │ │ 0056     │ │ 00878    │            │
│  │ 元大台灣50│ │ 元大高股息│ │ 國泰永續  │            │
│  │ 105.25   │ │ 51.60    │ │ 21.35    │            │
│  │ +0.48% ▲ │ │ +1.98% ▲ │ │ -0.23% ▼ │            │
│  │ 量:1234萬 │ │ 量:892萬  │ │ 量:456萬  │            │
│  └──────────┘ └──────────┘ └──────────┘            │
└─────────────────────────────────────────────────────┘
```

- 無自選時顯示提示文字：「點擊下方表格的 ☆ 加入追蹤」
- 右上角顯示最後更新時間與狀態燈（● 綠色 = 正常，● 紅色 = 刷新失敗）
- `[收盤記錄]` 按鈕放在 header 右側，點擊呼叫 `POST /etf/close`

### 篩選器表格修改

- 最左欄新增 ★/☆ 圖示（☆ = 未追蹤，★ = 追蹤中）
- 點擊圖示呼叫 `toggle`，成功後即時更新動態區塊
- 已追蹤的列可選擇性加上淡藍色左邊框以利辨識

---

## 錯誤處理

| 情境 | 處理方式 |
|------|----------|
| yfinance 抓取失敗 | 該 ETF 回傳 `null` 值，卡片顯示「—」，不中斷其他 ETF |
| `watchlist.json` 不存在 | 後端自動建立空陣列檔案 |
| `etf_history.json` 不存在 | 後端自動建立空陣列檔案 |
| 前端 30 秒刷新失敗 | 狀態燈變紅，保留上次數據，下次刷新正常後自動恢復 |
| `/etf/close` 自選清單為空 | 回傳 `{"recorded": 0}`，不報錯 |

---

## 不在本次範圍內

- 排程自動收盤記錄（需 cron job）—— 目前手動觸發
- 歷史圖表視覺化 —— 可之後加
- 通知功能（漲跌超過閾值）—— 可之後串接 multi-agent
- 成交量異常偵測 —— 可之後加

# ETF Tracker

台股主動型 ETF 追蹤系統，結合多智能體量化分析與即時儀表板。

## 功能

### ETF 篩選器 `/etf`
- 搜尋全台 ETF（代號／名稱）
- 依類型篩選（主動型、指數型⋯）
- 每筆顯示即時價格、今日漲跌幅、1 個月／3 個月／1 年報酬率、波動度、Sharpe 比率
- 點擊 ☆ 加入追蹤清單

### ETF 追蹤儀表板 `/etf/dashboard`
- 追蹤中的 ETF 即時數據（每 5 秒自動刷新）
- KPI 卡片：追蹤數、今日漲跌家數、總成交量
- 持倉明細表格
- ETF 選擇器：自由切換要顯示的 ETF，圖表與 KPI 即時聯動
- 近 5 日累積漲跌幅折線圖
- 今日成交量分佈長條圖
- 近 30 日總成交量趨勢圖（億）
- 近 30 日各 ETF 成交量堆疊圖（萬）

### 多智能體股票分析 `/stream/{ticker}`
輸入任意股票代號，三個 AI Agent 平行分析後合成建議：
- **量化 Agent**：技術指標、動能、波動度
- **策略 Agent**：趨勢判斷、進出場訊號
- **新聞 Agent**：近期重要消息彙整
- **Supervisor**：整合三方結論，輸出最終建議

結果透過 SSE 串流即時推送，每個 Agent 完成就立刻顯示。

## 技術架構

```
frontend/
  index.html          # 股票分析主頁
  etf.html            # ETF 篩選器
  etf-dashboard.html  # 追蹤儀表板

api.py                # FastAPI 後端，所有 HTTP 路由

agents/
  supervisor.py       # 統籌三個 Agent 並合成結論
  quant_agent.py
  strategy_agent.py
  news_agent.py

tools/
  etf_tool.py         # ETF 績效指標計算
  dashboard_tool.py   # 儀表板資料彙整
  watchlist_tool.py   # 追蹤清單讀寫、即時報價
  quant_tools.py      # 量化技術指標
  strategy_tools.py   # 策略訊號
  news_tool.py        # 新聞抓取

data/
  tw_etf_list.json    # 台股 ETF 靜態清單（代號、名稱、類型、費用率、規模）

tests/                # pytest 單元測試
```

**後端**：FastAPI + yfinance + Anthropic Claude API  
**前端**：原生 HTML/CSS/JS + Chart.js（無框架）

## 安裝與啟動

```bash
# 安裝依賴
pip install -r requirements.txt

# 設定環境變數
cp .env.example .env
# 填入 ANTHROPIC_API_KEY

# 啟動伺服器
uvicorn api:app --reload
```

瀏覽器開啟 `http://localhost:8000`

## 測試

```bash
pytest tests/ -v
```

## 注意事項

- 成交量資料來自 yfinance，為**總成交量**，無法拆分買入／賣出方向
- yfinance 盤中資料約每 1-2 分鐘更新一次
- AI 分析結果僅供參考，不構成投資建議

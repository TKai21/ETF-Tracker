# api.py
import json
import json as _json
import os as _os
import queue
import sys
import threading
import yfinance as yf
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from tools.etf_tool import fetch_etf_metrics

_ETF_LIST_PATH = _os.path.join(_os.path.dirname(__file__), "data", "tw_etf_list.json")
with open(_ETF_LIST_PATH, encoding="utf-8") as _f:
    ETF_LIST: list[dict] = _json.load(_f)


def __getattr__(name: str):
    """Lazy-load heavy dependencies to allow mocking in tests."""
    if name == "StockSupervisor":
        from agents.supervisor import StockSupervisor as _SC
        return _SC
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


app = FastAPI(title="Stock Multi-Agent Analysis API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

WATCHLIST_TICKERS = ["TSM", "NVDA", "QQQ", "0050.TW", "SPY"]


@app.get("/stream/{ticker}")
def stream_analyze(ticker: str):
    """SSE streaming analysis — each agent result sent immediately when ready."""

    def event_stream():
        supervisor = sys.modules[__name__].StockSupervisor()
        q: queue.Queue = queue.Queue()

        def run_agent(name: str, fn):
            try:
                result = fn(ticker)
                q.put({"type": name, "data": result})
            except Exception as e:
                q.put({"type": name, "data": {"conclusion": f"分析失敗: {e}", "iterations": 0}})

        threads = [
            threading.Thread(target=run_agent, args=("quant",    supervisor.quant.analyze),    daemon=True),
            threading.Thread(target=run_agent, args=("strategy", supervisor.strategy.analyze), daemon=True),
            threading.Thread(target=run_agent, args=("news",     supervisor.news.analyze),     daemon=True),
        ]
        for t in threads:
            t.start()

        results = {}
        for _ in range(3):
            item = q.get()
            results[item["type"]] = item["data"]
            yield f"data: {json.dumps(item, ensure_ascii=False)}\n\n"

        for t in threads:
            t.join()

        # Supervisor synthesis
        quant_r    = results.get("quant",    {"conclusion": "", "iterations": 0})
        strategy_r = results.get("strategy", {"conclusion": "", "iterations": 0})
        news_r     = results.get("news",     {"conclusion": "", "iterations": 0})

        final_text = supervisor.synthesize(ticker, quant_r, strategy_r, news_r)

        final_payload = {
            "type": "final",
            "data": {
                "ticker":   ticker,
                "quant":    quant_r,
                "strategy": strategy_r,
                "news":     news_r,
                "final":    final_text,
            },
        }
        yield f"data: {json.dumps(final_payload, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection":    "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/analyze/{ticker}")
def analyze(ticker: str):
    """Full multi-agent analysis (non-streaming, kept for compatibility)."""
    supervisor = sys.modules[__name__].StockSupervisor()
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


# Serve frontend — must be last
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")

# api.py
import sys
import yfinance as yf
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles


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


@app.get("/analyze/{ticker}")
def analyze(ticker: str):
    """Full multi-agent analysis with backtest."""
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


# Serve frontend — must be last
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")

# tools/watchlist_tool.py
import json
from datetime import date
from pathlib import Path

import yfinance as yf

_BASE = Path(__file__).parent.parent / "data"
_BASE.mkdir(parents=True, exist_ok=True)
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

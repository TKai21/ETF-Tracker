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
            hist = yf.Ticker(ticker).history(period="14mo")
            metrics = _calc_metrics(hist)
        except Exception:
            metrics = {
                "price": None, "change_pct": None,
                "return_1m": None, "return_3m": None, "return_1y": None,
                "volatility_1y": None, "sharpe_1y": None,
            }
        results.append({"ticker": ticker, **metrics})
    return results

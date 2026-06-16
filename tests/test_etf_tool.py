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

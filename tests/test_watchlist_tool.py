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

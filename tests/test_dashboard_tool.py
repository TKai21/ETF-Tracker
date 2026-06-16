# tests/test_dashboard_tool.py
import pandas as pd
from datetime import date
from unittest.mock import patch, MagicMock


# ── helpers ──────────────────────────────────────────────────────────────────

def _make_hist(n=30, start=100.0):
    """建立 n 筆假歷史資料（交易日頻率）。"""
    dates = pd.date_range("2026-06-02", periods=n, freq="B")
    close  = [start + i * 0.5 for i in range(n)]
    high   = [p * 1.005 for p in close]
    low    = [p * 0.995 for p in close]
    volume = [30_000_000 + i * 1_000_000 for i in range(n)]
    return pd.DataFrame(
        {"Close": close, "High": high, "Low": low, "Volume": volume},
        index=dates,
    )


# ── get_market_status ─────────────────────────────────────────────────────────

def test_market_status_returns_dict_keys():
    from tools.dashboard_tool import get_market_status
    fake = _make_hist(5)
    mock_t = MagicMock()
    mock_t.history.return_value = fake
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t):
        result = get_market_status()
    assert "status" in result
    assert "last_trade_date" in result


def test_market_status_live_when_today():
    from tools.dashboard_tool import get_market_status
    # 假設最後一筆是今天
    today = date.today()
    dates = pd.date_range(end=today, periods=5, freq="B")
    fake = pd.DataFrame(
        {"Close": [100.0] * 5, "High": [101.0] * 5,
         "Low": [99.0] * 5, "Volume": [1_000_000] * 5},
        index=dates,
    )
    mock_t = MagicMock()
    mock_t.history.return_value = fake
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t):
        result = get_market_status()
    assert result["status"] == "即時"


def test_market_status_prev_when_not_today():
    from tools.dashboard_tool import get_market_status
    fake = _make_hist(5)   # 日期落在 2026-06-02~2026-06-13，不等於今天
    mock_t = MagicMock()
    mock_t.history.return_value = fake
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t):
        result = get_market_status()
    assert result["status"] == "上一交易日"


def test_market_status_closed_on_empty():
    from tools.dashboard_tool import get_market_status
    mock_t = MagicMock()
    mock_t.history.return_value = pd.DataFrame()
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t):
        result = get_market_status()
    assert result["status"] == "休市"
    assert result["last_trade_date"] == ""


def test_market_status_closed_on_exception():
    from tools.dashboard_tool import get_market_status
    mock_t = MagicMock()
    mock_t.history.side_effect = Exception("network error")
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t):
        result = get_market_status()
    assert result["status"] == "休市"


# ── get_dashboard_data ────────────────────────────────────────────────────────

FAKE_STATUS = {"status": "上一交易日", "last_trade_date": "2026-06-13"}


def test_dashboard_data_empty_tickers():
    from tools.dashboard_tool import get_dashboard_data
    with patch("tools.dashboard_tool.get_market_status", return_value=FAKE_STATUS):
        result = get_dashboard_data([], {})
    assert result["summary"]["count"] == 0
    assert result["items"] == []
    assert result["history"]["series"] == []


def test_dashboard_data_required_keys():
    from tools.dashboard_tool import get_dashboard_data
    fake = _make_hist(10)
    mock_t = MagicMock()
    mock_t.history.return_value = fake
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t), \
         patch("tools.dashboard_tool.get_market_status", return_value=FAKE_STATUS):
        result = get_dashboard_data(["0050.TW"], {"0050.TW": "元大台灣50"})
    for key in ["date", "market_status", "last_trade_date", "summary", "items", "history"]:
        assert key in result, f"missing top-level key: {key}"


def test_dashboard_data_item_keys():
    from tools.dashboard_tool import get_dashboard_data
    fake = _make_hist(10)
    mock_t = MagicMock()
    mock_t.history.return_value = fake
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t), \
         patch("tools.dashboard_tool.get_market_status", return_value=FAKE_STATUS):
        result = get_dashboard_data(["0050.TW"], {"0050.TW": "元大台灣50"})
    item = result["items"][0]
    for key in ["ticker", "name", "status", "price", "change", "change_pct", "volume", "data_date"]:
        assert key in item, f"missing item key: {key}"


def test_dashboard_data_summary_counts():
    from tools.dashboard_tool import get_dashboard_data
    fake = _make_hist(10)
    mock_t = MagicMock()
    mock_t.history.return_value = fake
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t), \
         patch("tools.dashboard_tool.get_market_status", return_value=FAKE_STATUS):
        # 單 ticker，close 持續上漲 → change_pct > 0
        result = get_dashboard_data(["0050.TW"], {"0050.TW": "元大台灣50"})
    assert result["summary"]["count"] == 1
    assert result["summary"]["up"] == 1
    assert result["summary"]["down"] == 0


def test_dashboard_data_history_five_dates():
    from tools.dashboard_tool import get_dashboard_data
    fake = _make_hist(10)
    mock_t = MagicMock()
    mock_t.history.return_value = fake
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t), \
         patch("tools.dashboard_tool.get_market_status", return_value=FAKE_STATUS):
        result = get_dashboard_data(["0050.TW"], {"0050.TW": "元大台灣50"})
    assert len(result["history"]["dates"]) == 5
    assert len(result["history"]["series"][0]["values"]) == 5


def test_dashboard_data_failed_ticker_returns_nulls():
    from tools.dashboard_tool import get_dashboard_data
    mock_t = MagicMock()
    mock_t.history.side_effect = Exception("fail")
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t), \
         patch("tools.dashboard_tool.get_market_status", return_value=FAKE_STATUS):
        result = get_dashboard_data(["BAD.TW"], {})
    item = result["items"][0]
    assert item["price"] is None
    assert item["change"] is None
    # 失敗 ticker 不中斷，count 仍為 1
    assert result["summary"]["count"] == 1


def test_dashboard_data_history_cumulative_baseline():
    from tools.dashboard_tool import get_dashboard_data
    fake = _make_hist(30)
    mock_t = MagicMock()
    mock_t.history.return_value = fake
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t), \
         patch("tools.dashboard_tool.get_market_status", return_value=FAKE_STATUS):
        result = get_dashboard_data(["0050.TW"], {"0050.TW": "元大台灣50"})
    # 第一天的累積漲跌幅相對自身 = 0.0
    assert result["history"]["series"][0]["values"][0] == 0.0


def test_dashboard_data_volume_history_keys():
    from tools.dashboard_tool import get_dashboard_data
    fake = _make_hist(30)
    mock_t = MagicMock()
    mock_t.history.return_value = fake
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t), \
         patch("tools.dashboard_tool.get_market_status", return_value=FAKE_STATUS):
        result = get_dashboard_data(["0050.TW"], {"0050.TW": "元大台灣50"})
    vh = result["volume_history"]
    assert "dates" in vh and "total_b" in vh and "series" in vh


def test_dashboard_data_volume_history_length():
    from tools.dashboard_tool import get_dashboard_data
    fake = _make_hist(30)
    mock_t = MagicMock()
    mock_t.history.return_value = fake
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t), \
         patch("tools.dashboard_tool.get_market_status", return_value=FAKE_STATUS):
        result = get_dashboard_data(["0050.TW"], {"0050.TW": "元大台灣50"})
    vh = result["volume_history"]
    assert len(vh["dates"]) == 30
    assert len(vh["total_b"]) == 30
    assert len(vh["series"][0]["values"]) == 30


def test_dashboard_data_volume_history_total_b_positive():
    from tools.dashboard_tool import get_dashboard_data
    fake = _make_hist(30)
    mock_t = MagicMock()
    mock_t.history.return_value = fake
    with patch("tools.dashboard_tool.yf.Ticker", return_value=mock_t), \
         patch("tools.dashboard_tool.get_market_status", return_value=FAKE_STATUS):
        result = get_dashboard_data(["0050.TW"], {"0050.TW": "元大台灣50"})
    assert all(v > 0 for v in result["volume_history"]["total_b"])


def test_dashboard_data_volume_history_empty_tickers():
    from tools.dashboard_tool import get_dashboard_data
    with patch("tools.dashboard_tool.get_market_status", return_value=FAKE_STATUS):
        result = get_dashboard_data([], {})
    vh = result["volume_history"]
    assert vh["dates"] == []
    assert vh["total_b"] == []
    assert vh["series"] == []

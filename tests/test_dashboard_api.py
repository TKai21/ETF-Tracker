# tests/test_dashboard_api.py
from unittest.mock import patch
import pytest

FAKE_DASHBOARD = {
    "date": "2026-06-16",
    "market_status": "上一交易日",
    "last_trade_date": "2026-06-13",
    "summary": {"count": 1, "up": 1, "down": 0, "total_volume_b": 0.37},
    "items": [{
        "ticker": "0050.TW", "name": "元大台灣50",
        "status": "上一交易日", "price": 105.25,
        "change": 0.48, "change_pct": 0.46,
        "volume": 36538293, "data_date": "6/13",
    }],
    "history": {
        "dates": ["6/9", "6/10", "6/11", "6/12", "6/13"],
        "series": [{"ticker": "0050", "values": [0.0, 0.5, 1.0, 0.8, 1.2]}],
    },
}

EMPTY_DASHBOARD = {
    "date": "2026-06-16",
    "market_status": "休市",
    "last_trade_date": "",
    "summary": {"count": 0, "up": 0, "down": 0, "total_volume_b": 0.0},
    "items": [],
    "history": {"dates": [], "series": []},
}


def _get_client():
    import importlib
    import api as api_module
    importlib.reload(api_module)
    from fastapi.testclient import TestClient
    return TestClient(api_module.app)


def test_dashboard_data_returns_200():
    client = _get_client()
    with patch("api.read_watchlist", return_value=["0050.TW"]), \
         patch("api.get_dashboard_data", return_value=FAKE_DASHBOARD):
        resp = client.get("/etf/dashboard/data")
    assert resp.status_code == 200


def test_dashboard_data_has_required_keys():
    client = _get_client()
    with patch("api.read_watchlist", return_value=["0050.TW"]), \
         patch("api.get_dashboard_data", return_value=FAKE_DASHBOARD):
        resp = client.get("/etf/dashboard/data")
    data = resp.json()
    for key in ["date", "market_status", "last_trade_date", "summary", "items", "history"]:
        assert key in data, f"missing: {key}"


def test_dashboard_data_empty_watchlist():
    client = _get_client()
    with patch("api.read_watchlist", return_value=[]), \
         patch("api.get_dashboard_data", return_value=EMPTY_DASHBOARD):
        resp = client.get("/etf/dashboard/data")
    assert resp.status_code == 200
    data = resp.json()
    assert data["summary"]["count"] == 0
    assert data["items"] == []


def test_dashboard_data_passes_tickers_to_tool():
    """確認 endpoint 把 watchlist tickers 傳給 get_dashboard_data。"""
    client = _get_client()
    with patch("api.read_watchlist", return_value=["0050.TW", "0056.TW"]), \
         patch("api.get_dashboard_data", return_value=FAKE_DASHBOARD) as mock_fn:
        client.get("/etf/dashboard/data")
    args, _ = mock_fn.call_args
    assert args[0] == ["0050.TW", "0056.TW"]


def test_dashboard_page_returns_200():
    """GET /etf/dashboard 應回傳 HTML 頁面。"""
    import os
    os.makedirs("frontend", exist_ok=True)
    placeholder = "frontend/etf-dashboard.html"
    existed = os.path.exists(placeholder)
    if not existed:
        with open(placeholder, "w") as f:
            f.write("<html></html>")
    client = _get_client()
    resp = client.get("/etf/dashboard")
    if not existed:
        os.remove(placeholder)
    assert resp.status_code == 200


def test_dashboard_data_summary_structure():
    client = _get_client()
    with patch("api.read_watchlist", return_value=["0050.TW"]), \
         patch("api.get_dashboard_data", return_value=FAKE_DASHBOARD):
        resp = client.get("/etf/dashboard/data")
    summary = resp.json()["summary"]
    for key in ["count", "up", "down", "total_volume_b"]:
        assert key in summary, f"missing summary key: {key}"

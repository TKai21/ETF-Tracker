# tests/test_watchlist_api.py
from unittest.mock import patch
import pytest


FAKE_LIVE = [
    {"ticker": "0050.TW", "name": "元大台灣50", "price": 105.25,
     "change_pct": 0.48, "volume": 12340000, "is_52w_high": False, "is_52w_low": False}
]


def _get_client():
    import importlib
    import api as api_module
    importlib.reload(api_module)
    from fastapi.testclient import TestClient
    return TestClient(api_module.app)


def test_watchlist_live_returns_200():
    client = _get_client()
    with patch("api.read_watchlist", return_value=["0050.TW"]), \
         patch("api.fetch_live_data", return_value=FAKE_LIVE):
        resp = client.get("/etf/watchlist/live")
    assert resp.status_code == 200


def test_watchlist_live_returns_list():
    client = _get_client()
    with patch("api.read_watchlist", return_value=["0050.TW"]), \
         patch("api.fetch_live_data", return_value=FAKE_LIVE):
        resp = client.get("/etf/watchlist/live")
    assert isinstance(resp.json(), list)


def test_watchlist_live_empty_when_no_watchlist():
    client = _get_client()
    with patch("api.read_watchlist", return_value=[]), \
         patch("api.fetch_live_data", return_value=[]):
        resp = client.get("/etf/watchlist/live")
    assert resp.json() == []


def test_watchlist_live_item_keys():
    client = _get_client()
    with patch("api.read_watchlist", return_value=["0050.TW"]), \
         patch("api.fetch_live_data", return_value=FAKE_LIVE):
        resp = client.get("/etf/watchlist/live")
    item = resp.json()[0]
    for key in ["ticker", "name", "price", "change_pct", "volume", "is_52w_high", "is_52w_low"]:
        assert key in item, f"missing: {key}"


def test_watchlist_toggle_add():
    client = _get_client()
    with patch("api.read_watchlist", return_value=[]), \
         patch("api.write_watchlist") as mock_write:
        resp = client.post("/etf/watchlist/toggle", json={"ticker": "0050.TW"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["action"] == "added"
    assert data["ticker"] == "0050.TW"
    mock_write.assert_called_once_with(["0050.TW"])


def test_watchlist_toggle_remove():
    client = _get_client()
    with patch("api.read_watchlist", return_value=["0050.TW"]), \
         patch("api.write_watchlist") as mock_write:
        resp = client.post("/etf/watchlist/toggle", json={"ticker": "0050.TW"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["action"] == "removed"
    mock_write.assert_called_once_with([])


def test_etf_close_returns_recorded():
    client = _get_client()
    with patch("api.read_watchlist", return_value=["0050.TW"]), \
         patch("api.record_close", return_value={"recorded": 1, "date": "2026-06-16"}):
        resp = client.post("/etf/close")
    assert resp.status_code == 200
    data = resp.json()
    assert "recorded" in data
    assert "date" in data


def test_etf_close_empty_watchlist():
    client = _get_client()
    with patch("api.read_watchlist", return_value=[]), \
         patch("api.record_close", return_value={"recorded": 0, "date": "2026-06-16"}):
        resp = client.post("/etf/close")
    assert resp.json()["recorded"] == 0

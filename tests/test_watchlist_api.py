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
    import api as api_module
    client = _get_client()
    with patch.object(api_module, "_wl_cache", FAKE_LIVE), \
         patch("api.read_watchlist", return_value=["0050.TW"]):
        resp = client.get("/etf/watchlist/live")
    assert resp.status_code == 200


def test_watchlist_live_returns_list():
    import api as api_module
    client = _get_client()
    with patch.object(api_module, "_wl_cache", FAKE_LIVE), \
         patch("api.read_watchlist", return_value=["0050.TW"]):
        resp = client.get("/etf/watchlist/live")
    assert isinstance(resp.json(), list)


def test_watchlist_live_empty_when_no_watchlist():
    import api as api_module
    client = _get_client()
    with patch.object(api_module, "_wl_cache", []), \
         patch("api.read_watchlist", return_value=[]):
        resp = client.get("/etf/watchlist/live")
    assert resp.json() == []


def test_watchlist_live_item_keys():
    import api as api_module
    client = _get_client()
    with patch.object(api_module, "_wl_cache", FAKE_LIVE), \
         patch("api.read_watchlist", return_value=["0050.TW"]):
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


def test_watchlist_live_fetches_missing_tickers():
    """新加入的 ticker 若不在快取中，應補抓後一起回傳。"""
    import api as api_module

    CACHED = [{"ticker": "0050.TW", "name": "元大台灣50", "price": 105.0,
               "change_pct": 0.5, "volume": 10000000, "is_52w_high": False, "is_52w_low": False}]
    FRESH  = [{"ticker": "0056.TW", "name": "元大高股息", "price": 35.0,
               "change_pct": 0.1, "volume": 5000000, "is_52w_high": False, "is_52w_low": False}]

    client = _get_client()
    with patch.object(api_module, "_wl_cache", CACHED), \
         patch("api.read_watchlist", return_value=["0050.TW", "0056.TW"]), \
         patch("api.fetch_live_data", return_value=FRESH) as mock_fetch:
        resp = client.get("/etf/watchlist/live")

    assert resp.status_code == 200
    tickers_returned = {item["ticker"] for item in resp.json()}
    assert "0050.TW" in tickers_returned   # from cache
    assert "0056.TW" in tickers_returned   # freshly fetched
    # Should only fetch the missing ticker, not the cached one
    mock_fetch.assert_called_once_with(["0056.TW"], mock_fetch.call_args[0][1])

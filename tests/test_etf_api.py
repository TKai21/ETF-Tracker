# tests/test_etf_api.py
from unittest.mock import patch
import pytest


FAKE_METRICS = [
    {
        "ticker": "0050.TW",
        "price": 148.5, "change_pct": 1.2,
        "return_1m": 3.5, "return_3m": 8.2, "return_1y": 22.1,
        "volatility_1y": 14.3, "sharpe_1y": 1.28,
    }
]

FAKE_ETF_LIST = [
    {"ticker": "0050.TW", "name": "元大台灣50", "type": "寬基指數",
     "expense_ratio": 0.46, "aum_b": 382.5},
    {"ticker": "0056.TW", "name": "元大高股息", "type": "高息型",
     "expense_ratio": 0.66, "aum_b": 398.7},
]


def _get_client():
    import importlib
    import api as api_module
    importlib.reload(api_module)
    from fastapi.testclient import TestClient
    return TestClient(api_module.app)


def test_etf_list_returns_200():
    client = _get_client()
    with patch("api.ETF_LIST", FAKE_ETF_LIST), \
         patch("api.fetch_etf_metrics", return_value=FAKE_METRICS):
        resp = client.get("/etf/list")
    assert resp.status_code == 200


def test_etf_list_response_structure():
    client = _get_client()
    with patch("api.ETF_LIST", FAKE_ETF_LIST), \
         patch("api.fetch_etf_metrics", return_value=FAKE_METRICS):
        resp = client.get("/etf/list")
    data = resp.json()
    assert "total" in data
    assert "page" in data
    assert "page_size" in data
    assert "items" in data
    assert isinstance(data["items"], list)


def test_etf_list_item_has_all_fields():
    client = _get_client()
    with patch("api.ETF_LIST", FAKE_ETF_LIST), \
         patch("api.fetch_etf_metrics", return_value=FAKE_METRICS):
        resp = client.get("/etf/list")
    item = resp.json()["items"][0]
    for key in ["ticker", "name", "type", "expense_ratio", "aum_b",
                "price", "change_pct", "return_1m", "return_3m",
                "return_1y", "volatility_1y", "sharpe_1y"]:
        assert key in item, f"missing key: {key}"


def test_etf_list_search_by_ticker():
    client = _get_client()
    with patch("api.ETF_LIST", FAKE_ETF_LIST), \
         patch("api.fetch_etf_metrics", return_value=FAKE_METRICS):
        resp = client.get("/etf/list?search=0050")
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["ticker"] == "0050.TW"


def test_etf_list_search_by_name():
    client = _get_client()
    with patch("api.ETF_LIST", FAKE_ETF_LIST), \
         patch("api.fetch_etf_metrics", return_value=FAKE_METRICS):
        resp = client.get("/etf/list?search=高股息")
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["name"] == "元大高股息"


def test_etf_list_filter_by_type():
    client = _get_client()
    with patch("api.ETF_LIST", FAKE_ETF_LIST), \
         patch("api.fetch_etf_metrics", return_value=FAKE_METRICS):
        resp = client.get("/etf/list?type=高息型")
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["type"] == "高息型"


def test_etf_list_pagination():
    big_list = [
        {"ticker": f"{i:04d}.TW", "name": f"ETF {i}", "type": "寬基指數",
         "expense_ratio": 0.45, "aum_b": 10.0}
        for i in range(100)
    ]
    fake_metrics = [
        {"ticker": f"{i:04d}.TW", "price": 100.0, "change_pct": 0.0,
         "return_1m": None, "return_3m": None, "return_1y": None,
         "volatility_1y": None, "sharpe_1y": None}
        for i in range(50)
    ]
    client = _get_client()
    with patch("api.ETF_LIST", big_list), \
         patch("api.fetch_etf_metrics", return_value=fake_metrics):
        resp = client.get("/etf/list?page=1&page_size=50")
    data = resp.json()
    assert data["total"] == 100
    assert data["page"] == 1
    assert len(data["items"]) == 50

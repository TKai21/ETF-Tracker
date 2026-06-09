# tests/test_api.py
from unittest.mock import patch, MagicMock
import pytest


def make_full_result(ticker='TSM'):
    return {
        "ticker": ticker,
        "quant":    {"agent": "Quant Agent",    "conclusion": "量化結論", "iterations": 1},
        "strategy": {"agent": "Strategy Agent", "conclusion": "策略結論", "iterations": 1},
        "news":     {"agent": "News Agent",     "conclusion": "新聞結論", "iterations": 1},
        "final":    "最終結論：建議買入",
    }


def test_analyze_endpoint_returns_200():
    mock_supervisor = MagicMock()
    mock_supervisor.analyze.return_value = make_full_result()
    with patch('api.StockSupervisor', return_value=mock_supervisor):
        import importlib
        import api as api_module
        importlib.reload(api_module)
        from fastapi.testclient import TestClient
        client = TestClient(api_module.app)
        resp = client.get('/analyze/TSM')
    assert resp.status_code == 200


def test_analyze_endpoint_returns_required_keys():
    mock_supervisor = MagicMock()
    mock_supervisor.analyze.return_value = make_full_result()
    with patch('api.StockSupervisor', return_value=mock_supervisor):
        import importlib
        import api as api_module
        importlib.reload(api_module)
        from fastapi.testclient import TestClient
        client = TestClient(api_module.app)
        resp = client.get('/analyze/TSM')
    data = resp.json()
    for key in ['ticker', 'quant', 'strategy', 'news', 'final']:
        assert key in data

# tests/tools/test_strategy_tools.py
from unittest.mock import patch, MagicMock
import pandas as pd
import numpy as np
import pytest


def make_mock_history(n=300):
    np.random.seed(99)
    prices = 100 + np.cumsum(np.random.randn(n) * 0.5)
    return pd.DataFrame({
        'Open':   prices * 0.999,
        'High':   prices * 1.010,
        'Low':    prices * 0.990,
        'Close':  prices,
        'Volume': np.random.randint(1_000_000, 10_000_000, n),
    }, index=pd.date_range('2019-01-01', periods=n, freq='B'))


def test_run_trend_following_returns_string():
    from tools.strategy_tools import run_trend_following
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history()
    with patch('tools.strategy_tools.yf.Ticker', return_value=mock_ticker):
        result = run_trend_following('TSM')
    assert isinstance(result, str)


def test_run_trend_following_contains_metrics():
    from tools.strategy_tools import run_trend_following
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history()
    with patch('tools.strategy_tools.yf.Ticker', return_value=mock_ticker):
        result = run_trend_following('TSM')
    for kw in ['勝率', '年化報酬率', '最大回撤', '夏普比率', 'MA20', 'MA60']:
        assert kw in result, f"Missing: {kw}"


def test_run_mean_reversion_returns_string():
    from tools.strategy_tools import run_mean_reversion
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history()
    with patch('tools.strategy_tools.yf.Ticker', return_value=mock_ticker):
        result = run_mean_reversion('TSM')
    assert isinstance(result, str)


def test_run_mean_reversion_contains_metrics():
    from tools.strategy_tools import run_mean_reversion
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history()
    with patch('tools.strategy_tools.yf.Ticker', return_value=mock_ticker):
        result = run_mean_reversion('TSM')
    for kw in ['勝率', '年化報酬率', '最大回撤', '夏普比率', 'Z-Score']:
        assert kw in result, f"Missing: {kw}"

# tests/tools/test_quant_tools.py
from unittest.mock import patch, MagicMock
import pandas as pd
import numpy as np
import pytest


def make_mock_history(n=300):
    np.random.seed(42)
    prices = 100 + np.cumsum(np.random.randn(n) * 0.5)
    return pd.DataFrame({
        'Open':   prices * 0.999,
        'High':   prices * 1.010,
        'Low':    prices * 0.990,
        'Close':  prices,
        'Volume': np.random.randint(1_000_000, 10_000_000, n),
    }, index=pd.date_range('2019-01-01', periods=n, freq='B'))


def test_calculate_indicators_returns_string():
    from tools.quant_tools import calculate_indicators
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history()
    with patch('tools.quant_tools.yf.Ticker', return_value=mock_ticker):
        result = calculate_indicators('TSM')
    assert isinstance(result, str)


def test_calculate_indicators_contains_all_indicators():
    from tools.quant_tools import calculate_indicators
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history()
    with patch('tools.quant_tools.yf.Ticker', return_value=mock_ticker):
        result = calculate_indicators('TSM')
    for keyword in ['RSI', 'MACD', 'MA20', 'MA60', 'Bollinger', 'Z-Score', 'ATR']:
        assert keyword in result, f"Missing: {keyword}"


def test_run_backtest_returns_string():
    from tools.quant_tools import run_backtest
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history(300)
    with patch('tools.quant_tools.yf.Ticker', return_value=mock_ticker):
        result = run_backtest('TSM', '5y')
    assert isinstance(result, str)


def test_run_backtest_contains_metrics():
    from tools.quant_tools import run_backtest
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history(300)
    with patch('tools.quant_tools.yf.Ticker', return_value=mock_ticker):
        result = run_backtest('TSM', '5y')
    for keyword in ['勝率', '年化報酬率', '最大回撤', '夏普比率', 'Buy & Hold']:
        assert keyword in result, f"Missing: {keyword}"


def test_run_backtest_insufficient_data():
    from tools.quant_tools import run_backtest
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history(30)
    with patch('tools.quant_tools.yf.Ticker', return_value=mock_ticker):
        result = run_backtest('TSM', '5y')
    assert '不足' in result or '失敗' in result

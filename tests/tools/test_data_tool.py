# tests/tools/test_data_tool.py
from unittest.mock import patch, MagicMock
import pandas as pd
import numpy as np
import pytest

def make_mock_history(n=250):
    prices = 100 + np.cumsum(np.random.randn(n) * 0.5)
    return pd.DataFrame({
        'Open':   prices * 0.999,
        'High':   prices * 1.010,
        'Low':    prices * 0.990,
        'Close':  prices,
        'Volume': np.random.randint(1_000_000, 10_000_000, n),
    }, index=pd.date_range('2019-01-01', periods=n, freq='B'))

def test_get_stock_data_returns_string():
    from tools.data_tool import get_stock_data
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history()
    with patch('tools.data_tool.yf.Ticker', return_value=mock_ticker):
        result = get_stock_data('TSM')
    assert isinstance(result, str)

def test_get_stock_data_contains_required_fields():
    from tools.data_tool import get_stock_data
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = make_mock_history()
    with patch('tools.data_tool.yf.Ticker', return_value=mock_ticker):
        result = get_stock_data('TSM')
    assert 'TSM' in result
    assert '最新收盤價' in result
    assert '平均成交量' in result
    assert '近5日' in result

def test_get_stock_data_empty_returns_error():
    from tools.data_tool import get_stock_data
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = pd.DataFrame()
    with patch('tools.data_tool.yf.Ticker', return_value=mock_ticker):
        result = get_stock_data('INVALID')
    assert '無法取得' in result or '失敗' in result

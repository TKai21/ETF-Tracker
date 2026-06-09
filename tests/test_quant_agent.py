# tests/test_quant_agent.py
from unittest.mock import patch
import pytest


def test_execute_tool_get_stock_data():
    from agents.quant_agent import execute_tool
    with patch('agents.quant_agent.get_stock_data', return_value='data_result') as mock:
        result = execute_tool('get_stock_data', {'ticker': 'TSM'})
    mock.assert_called_once_with(ticker='TSM')
    assert result == 'data_result'


def test_execute_tool_calculate_indicators():
    from agents.quant_agent import execute_tool
    with patch('agents.quant_agent.calculate_indicators', return_value='ind_result') as mock:
        result = execute_tool('calculate_indicators', {'ticker': 'TSM'})
    mock.assert_called_once_with(ticker='TSM')
    assert result == 'ind_result'


def test_execute_tool_run_backtest():
    from agents.quant_agent import execute_tool
    with patch('agents.quant_agent.run_backtest', return_value='bt_result') as mock:
        result = execute_tool('run_backtest', {'ticker': 'TSM', 'period': '5y'})
    mock.assert_called_once_with(ticker='TSM', period='5y')
    assert result == 'bt_result'


def test_execute_tool_calculate_kelly():
    from agents.quant_agent import execute_tool
    with patch('agents.quant_agent.calculate_kelly', return_value='kelly_result') as mock:
        result = execute_tool('calculate_kelly', {'win_rate': 0.6, 'avg_win': 5.0, 'avg_loss': 3.0})
    mock.assert_called_once_with(win_rate=0.6, avg_win=5.0, avg_loss=3.0)
    assert result == 'kelly_result'


def test_execute_tool_unknown_returns_not_found():
    from agents.quant_agent import execute_tool
    result = execute_tool('nonexistent_tool', {})
    assert 'not found' in result.lower() or '找不到' in result.lower()

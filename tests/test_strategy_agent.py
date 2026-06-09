# tests/test_strategy_agent.py
from unittest.mock import patch
import pytest


def test_execute_tool_run_trend_following():
    from agents.strategy_agent import execute_tool
    with patch('agents.strategy_agent.run_trend_following', return_value='tf_result') as mock:
        result = execute_tool('run_trend_following', {'ticker': 'TSM'})
    mock.assert_called_once_with(ticker='TSM')
    assert result == 'tf_result'


def test_execute_tool_run_mean_reversion():
    from agents.strategy_agent import execute_tool
    with patch('agents.strategy_agent.run_mean_reversion', return_value='mr_result') as mock:
        result = execute_tool('run_mean_reversion', {'ticker': 'TSM'})
    mock.assert_called_once_with(ticker='TSM')
    assert result == 'mr_result'


def test_execute_tool_get_stock_data():
    from agents.strategy_agent import execute_tool
    with patch('agents.strategy_agent.get_stock_data', return_value='data') as mock:
        result = execute_tool('get_stock_data', {'ticker': 'TSM'})
    mock.assert_called_once_with(ticker='TSM')
    assert result == 'data'

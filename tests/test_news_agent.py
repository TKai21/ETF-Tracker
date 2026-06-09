# tests/test_news_agent.py
from unittest.mock import patch
import pytest


def test_execute_tool_get_news_sentiment():
    from agents.news_agent import execute_tool
    with patch('agents.news_agent.get_news_sentiment', return_value='news_result') as mock:
        result = execute_tool('get_news_sentiment', {'ticker': 'TSM'})
    mock.assert_called_once_with(ticker='TSM')
    assert result == 'news_result'


def test_execute_tool_unknown():
    from agents.news_agent import execute_tool
    result = execute_tool('unknown', {})
    assert 'not found' in result.lower() or '找不到' in result.lower()

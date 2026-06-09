# tests/test_supervisor.py
from unittest.mock import patch, MagicMock
import pytest


def make_agent_result(agent_name, conclusion, iterations=1):
    return {"agent": agent_name, "conclusion": conclusion, "iterations": iterations}


def test_supervisor_analyze_returns_required_keys():
    from agents.supervisor import StockSupervisor

    quant_result    = make_agent_result("Quant Agent",    "量化結論：看多，信心70", 2)
    strategy_result = make_agent_result("Strategy Agent", "策略結論：趨勢跟蹤較佳", 1)
    news_result     = make_agent_result("News Agent",     "新聞情緒：偏多，分數65", 1)

    mock_quant    = MagicMock(); mock_quant.analyze.return_value = quant_result
    mock_strategy = MagicMock(); mock_strategy.analyze.return_value = strategy_result
    mock_news     = MagicMock(); mock_news.analyze.return_value = news_result

    mock_content  = MagicMock(); mock_content.text = "最終結論：建議買入 TSM"
    mock_response = MagicMock(); mock_response.content = [mock_content]
    mock_client   = MagicMock()
    mock_client.messages.create.return_value = mock_response

    with patch('agents.supervisor.QuantAgent',             return_value=mock_quant), \
         patch('agents.supervisor.StrategyAgent',          return_value=mock_strategy), \
         patch('agents.supervisor.NewsAgent',              return_value=mock_news), \
         patch('agents.supervisor.anthropic.Anthropic',   return_value=mock_client):
        supervisor = StockSupervisor()
        result = supervisor.analyze('TSM')

    assert 'ticker'   in result
    assert 'quant'    in result
    assert 'strategy' in result
    assert 'news'     in result
    assert 'final'    in result
    assert result['ticker'] == 'TSM'
    assert '最終結論' in result['final']

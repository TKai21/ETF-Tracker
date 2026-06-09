# tests/tools/test_news_tool.py
from unittest.mock import patch, MagicMock
import pytest

MOCK_RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Google News</title>
    <item><title>TSM surges on strong earnings beat</title></item>
    <item><title>TSMC faces supply chain risk warning</title></item>
    <item><title>Analysts upgrade TSM to buy rating</title></item>
    <item><title>Market neutral on chip sector outlook</title></item>
    <item><title>TSMC rally continues in Asian session</title></item>
  </channel>
</rss>"""


def test_get_news_sentiment_returns_string():
    from tools.news_tool import get_news_sentiment
    mock_resp = MagicMock()
    mock_resp.content = MOCK_RSS
    with patch('tools.news_tool.requests.get', return_value=mock_resp):
        result = get_news_sentiment('TSM')
    assert isinstance(result, str)


def test_get_news_sentiment_contains_fields():
    from tools.news_tool import get_news_sentiment
    mock_resp = MagicMock()
    mock_resp.content = MOCK_RSS
    with patch('tools.news_tool.requests.get', return_value=mock_resp):
        result = get_news_sentiment('TSM')
    assert 'TSM' in result
    assert '整體情緒' in result
    assert '正面' in result or '負面' in result or '中性' in result


def test_get_news_sentiment_request_failure_returns_error():
    from tools.news_tool import get_news_sentiment
    with patch('tools.news_tool.requests.get', side_effect=Exception("timeout")):
        result = get_news_sentiment('TSM')
    assert '失敗' in result

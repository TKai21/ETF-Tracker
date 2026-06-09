# tools/news_tool.py
import requests
import xml.etree.ElementTree as ET
import time

POSITIVE_WORDS = [
    '漲', '突破', '創高', '強勁', '獲利', 'beat', 'surge', 'rally',
    'bullish', 'upgrade', 'buy', 'outperform', 'record', 'strong',
]
NEGATIVE_WORDS = [
    '跌', '下修', '警示', '虧損', 'miss', 'drop', 'slump',
    'bearish', 'downgrade', 'sell', 'underperform', 'risk', 'concern',
]


def get_news_sentiment(ticker: str, company_name: str = "") -> str:
    query = company_name if company_name else ticker
    url = (
        f"https://news.google.com/rss/search"
        f"?q={query}&hl=en-US&gl=US&ceid=US:en"
    )
    try:
        time.sleep(0.5)
        resp = requests.get(
            url,
            timeout=10,
            headers={'User-Agent': 'Mozilla/5.0'},
        )
        root = ET.fromstring(resp.content)
        items = root.findall('.//item')[:5]

        results = []
        pos, neg, neu = 0, 0, 0

        for item in items:
            title_el = item.find('title')
            title = title_el.text if title_el is not None else ''
            text  = title.lower()

            if any(w in text for w in POSITIVE_WORDS):
                sentiment = '正面'; pos += 1
            elif any(w in text for w in NEGATIVE_WORDS):
                sentiment = '負面'; neg += 1
            else:
                sentiment = '中性'; neu += 1

            results.append(f"[{sentiment}] {title}")

        overall = '偏多' if pos > neg else '偏空' if neg > pos else '中性'

        return (
            f"新聞情緒分析 ({ticker}):\n"
            f"整體情緒: {overall}（正面:{pos} 負面:{neg} 中性:{neu}）\n\n"
            f"新聞列表:\n" + "\n".join(results)
        )
    except Exception as e:
        return f"新聞取得失敗: {str(e)}"

# agents/supervisor.py
import anthropic
import concurrent.futures
from dotenv import load_dotenv

from agents.quant_agent    import QuantAgent
from agents.strategy_agent import StrategyAgent
from agents.news_agent     import NewsAgent

SYSTEM_PROMPT = """
You are the supervisor of a multi-agent stock analysis system.
You receive conclusions from THREE independent agents who analyzed the same stock
WITHOUT seeing each other's work.

Your job:
1. Identify where agents AGREE (strong signals)
2. Identify where agents DISAGREE (explain why)
3. Give a FINAL recommendation: Buy / Hold / Sell
4. Give recommended position size % and buy amount (assume $10,000 capital)
5. Set stop loss level
6. Give overall confidence score (0-100)

Format your response clearly with sections.
Respond in Traditional Chinese (繁體中文).
""".strip()


class StockSupervisor:
    def __init__(self):
        load_dotenv()
        self.client   = anthropic.Anthropic()
        self.quant    = QuantAgent()
        self.strategy = StrategyAgent()
        self.news     = NewsAgent()

    def synthesize(self, ticker: str, quant_result: dict, strategy_result: dict, news_result: dict) -> str:
        """Supervisor synthesis — takes three agent results, returns final conclusion text."""
        query = (
            f"請整合以下三個獨立 agent 對 {ticker} 的分析結論：\n\n"
            f"=== Quant Agent（量化分析，{quant_result['iterations']} 次迭代）===\n"
            f"{quant_result['conclusion']}\n\n"
            f"=== Strategy Agent（策略比較，{strategy_result['iterations']} 次迭代）===\n"
            f"{strategy_result['conclusion']}\n\n"
            f"=== News Agent（新聞情緒）===\n"
            f"{news_result['conclusion']}\n\n"
            f"請給出最終投資建議。"
        )
        response = self.client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": query}],
        )
        return response.content[0].text

    def analyze(self, ticker: str) -> dict:
        # Run three agents in parallel — fully isolated
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            future_quant    = executor.submit(self.quant.analyze,    ticker)
            future_strategy = executor.submit(self.strategy.analyze, ticker)
            future_news     = executor.submit(self.news.analyze,     ticker)

            quant_result    = future_quant.result()
            strategy_result = future_strategy.result()
            news_result     = future_news.result()

        return {
            "ticker":   ticker,
            "quant":    quant_result,
            "strategy": strategy_result,
            "news":     news_result,
            "final":    self.synthesize(ticker, quant_result, strategy_result, news_result),
        }

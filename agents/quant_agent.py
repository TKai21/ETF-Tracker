# agents/quant_agent.py
import anthropic
from dotenv import load_dotenv

from tools.data_tool   import get_stock_data
from tools.quant_tools import calculate_indicators, run_backtest, calculate_kelly

SYSTEM_PROMPT = """
You are a quantitative analyst agent. Analyze stocks using ONLY mathematical and statistical methods.

Follow this exact sequence:
1. Call get_stock_data to get price data
2. Call calculate_indicators for technical indicators (RSI, MACD, MA, Bollinger, Z-Score, ATR)
3. Call run_backtest to get 5-year backtest results
4. Call calculate_kelly using the backtest win rate and avg win/loss

Your conclusion MUST include:
- Signal summary (bullish/bearish/neutral) based on indicators
- Backtest annual return %, Sharpe ratio, max drawdown %
- Recommended position size % and buy amount (assume $10,000 capital)
- Stop loss level
- Confidence score (0-100)

Be purely data-driven. No narrative, only numbers and signals.
Respond in Traditional Chinese (繁體中文).
""".strip()

TOOLS_SCHEMA = [
    {
        "name": "get_stock_data",
        "description": "Fetch historical OHLCV stock data",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {"type": "string", "description": "Stock ticker e.g. TSM, 2330.TW"},
                "period": {"type": "string", "description": "Period: 1y, 3y, 5y", "default": "5y"},
            },
            "required": ["ticker"],
        },
    },
    {
        "name": "calculate_indicators",
        "description": "Calculate technical indicators: RSI, MACD, MA, Bollinger Bands, Z-Score, ATR",
        "input_schema": {
            "type": "object",
            "properties": {"ticker": {"type": "string"}},
            "required": ["ticker"],
        },
    },
    {
        "name": "run_backtest",
        "description": "Run 5-year backtest using combined signal strategy (RSI + MACD + MA)",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {"type": "string"},
                "period": {"type": "string", "default": "5y"},
            },
            "required": ["ticker"],
        },
    },
    {
        "name": "calculate_kelly",
        "description": "Calculate Kelly Criterion position sizing",
        "input_schema": {
            "type": "object",
            "properties": {
                "win_rate":      {"type": "number", "description": "Win rate from backtest (0-1)"},
                "avg_win":       {"type": "number", "description": "Average win per trade (%)"},
                "avg_loss":      {"type": "number", "description": "Average loss per trade (%)"},
                "total_capital": {"type": "number", "description": "Total capital USD", "default": 10000},
            },
            "required": ["win_rate", "avg_win", "avg_loss"],
        },
    },
]


def execute_tool(tool_name: str, tool_input: dict) -> str:
    if tool_name == "get_stock_data":
        return get_stock_data(**tool_input)
    elif tool_name == "calculate_indicators":
        return calculate_indicators(**tool_input)
    elif tool_name == "run_backtest":
        return run_backtest(**tool_input)
    elif tool_name == "calculate_kelly":
        return calculate_kelly(**tool_input)
    return f"Tool not found: {tool_name}"


def run_react_loop(client: anthropic.Anthropic, messages: list) -> str:
    while True:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOLS_SCHEMA,
            messages=messages,
        )

        if response.stop_reason == "end_turn":
            for block in response.content:
                if hasattr(block, 'text'):
                    return block.text
            return ""

        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    })
            messages.append({"role": "user", "content": tool_results})


EVAL_CHECKLIST = """
檢查清單：
- 有技術指標訊號（RSI/MACD/MA）？
- 有回測年化報酬率？
- 有夏普比率？
- 有最大回撤？
- 有 Kelly 倉位建議？
- 有信心分數？

如果全部具備，只回答 "COMPLETE"。否則說明缺少什麼（一句話）。
"""


class QuantAgent:
    def __init__(self):
        load_dotenv()
        self.client = anthropic.Anthropic()

    def analyze(self, ticker: str) -> dict:
        query = (
            f"請對 {ticker} 進行完整的量化分析，"
            f"包含技術指標、5年回測結果、Kelly 倉位建議。"
        )
        messages = [{"role": "user", "content": query}]
        result = ""
        iterations = 0

        for i in range(3):
            iterations = i + 1
            result = run_react_loop(self.client, messages)

            eval_resp = self.client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=200,
                messages=[{
                    "role": "user",
                    "content": f"以下是量化分析結論：\n{result}\n\n{EVAL_CHECKLIST}",
                }],
            )
            eval_text = eval_resp.content[0].text

            if "COMPLETE" in eval_text:
                break

            messages.append({"role": "assistant", "content": result})
            messages.append({"role": "user", "content": f"分析不完整，請補充：{eval_text}"})

        return {"agent": "Quant Agent", "conclusion": result, "iterations": iterations}

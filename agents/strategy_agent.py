# agents/strategy_agent.py
import anthropic
from dotenv import load_dotenv

from tools.data_tool      import get_stock_data
from tools.strategy_tools import run_trend_following, run_mean_reversion

SYSTEM_PROMPT = """
You are a strategy analyst agent. Compare TWO trading strategies:
1. Trend Following (趨勢跟蹤): Enter on MA golden cross, exit on death cross
2. Mean Reversion (均值回歸): Enter when Z-Score < -1.5, exit when Z-Score > 0.5

Follow this sequence:
1. Call get_stock_data first
2. Call run_trend_following for trend strategy backtest
3. Call run_mean_reversion for mean reversion backtest
4. Compare: which has better Sharpe ratio? Win rate? Lower drawdown?
5. Recommend the BETTER strategy for current market conditions with reasoning

Respond in Traditional Chinese (繁體中文).
""".strip()

TOOLS_SCHEMA = [
    {
        "name": "get_stock_data",
        "description": "Fetch historical OHLCV stock data",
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
        "name": "run_trend_following",
        "description": "Backtest trend following strategy (MA golden/death cross)",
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
        "name": "run_mean_reversion",
        "description": "Backtest mean reversion strategy (Z-Score threshold)",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {"type": "string"},
                "period": {"type": "string", "default": "5y"},
            },
            "required": ["ticker"],
        },
    },
]


def execute_tool(tool_name: str, tool_input: dict) -> str:
    if tool_name == "get_stock_data":
        return get_stock_data(**tool_input)
    elif tool_name == "run_trend_following":
        return run_trend_following(**tool_input)
    elif tool_name == "run_mean_reversion":
        return run_mean_reversion(**tool_input)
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
- 有趨勢跟蹤策略回測結果？
- 有均值回歸策略回測結果？
- 有兩策略夏普比率比較？
- 有推薦策略及理由？

如果全部具備，只回答 "COMPLETE"。否則說明缺少什麼（一句話）。
"""


class StrategyAgent:
    def __init__(self):
        load_dotenv()
        self.client = anthropic.Anthropic()

    def analyze(self, ticker: str) -> dict:
        query = (
            f"請對 {ticker} 比較趨勢跟蹤與均值回歸兩種策略，"
            f"各自回測並推薦較適合當前市場條件的策略。"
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
                    "content": f"以下是策略分析結論：\n{result}\n\n{EVAL_CHECKLIST}",
                }],
            )
            eval_text = eval_resp.content[0].text

            if "COMPLETE" in eval_text:
                break

            messages.append({"role": "assistant", "content": result})
            messages.append({"role": "user", "content": f"分析不完整，請補充：{eval_text}"})

        return {"agent": "Strategy Agent", "conclusion": result, "iterations": iterations}

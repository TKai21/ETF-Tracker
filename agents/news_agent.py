# agents/news_agent.py
import anthropic
from dotenv import load_dotenv

from tools.news_tool import get_news_sentiment

SYSTEM_PROMPT = """
You are a news sentiment analyst. Your ONLY job is to analyze recent news sentiment.

Call get_news_sentiment and provide:
- Overall sentiment (bullish/bearish/neutral)
- Key positive catalysts (if any)
- Key risk factors (if any)
- Sentiment score (0-100, where 50=neutral, >50=bullish, <50=bearish)

Respond in Traditional Chinese (繁體中文).
""".strip()

TOOLS_SCHEMA = [
    {
        "name": "get_news_sentiment",
        "description": "Fetch and analyze latest news headlines sentiment via Google News RSS",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker":       {"type": "string", "description": "Stock ticker"},
                "company_name": {"type": "string", "description": "Company name for better search"},
            },
            "required": ["ticker"],
        },
    },
]


def execute_tool(tool_name: str, tool_input: dict) -> str:
    if tool_name == "get_news_sentiment":
        return get_news_sentiment(**tool_input)
    return f"Tool not found: {tool_name}"


def run_react_loop(client: anthropic.Anthropic, messages: list) -> str:
    while True:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2048,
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
- 有整體情緒判斷（偏多/偏空/中性）？
- 有正面催化劑或風險因素？
- 有情緒分數（0-100）？

如果全部具備，只回答 "COMPLETE"。否則說明缺少什麼（一句話）。
"""


class NewsAgent:
    def __init__(self):
        load_dotenv()
        self.client = anthropic.Anthropic()

    def analyze(self, ticker: str) -> dict:
        query = f"請分析 {ticker} 的最新新聞情緒，並給出情緒分數。"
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
                    "content": f"以下是新聞情緒分析：\n{result}\n\n{EVAL_CHECKLIST}",
                }],
            )
            eval_text = eval_resp.content[0].text

            if "COMPLETE" in eval_text:
                break

            messages.append({"role": "assistant", "content": result})
            messages.append({"role": "user", "content": f"分析不完整，請補充：{eval_text}"})

        return {"agent": "News Agent", "conclusion": result, "iterations": iterations}

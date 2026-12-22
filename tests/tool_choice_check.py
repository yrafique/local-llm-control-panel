#!/usr/bin/env python3
"""Ask a running server ten questions and check which tool the model picks, without running the tools.

    PYTHONPATH=. poetry run python tests/tool_choice_check.py mlx-community/Qwen2.5-1.5B-Instruct-4bit

Appends one JSON record to docs/tool_choice_check.json. A spot check, not a benchmark: ten questions, five tries each.
"""
import datetime
import json
import os
import pathlib
import platform
import sys

import requests

from server.tools.registry import get_all_tools

API = os.getenv("OPENAI_API_BASE", "http://localhost:7007/v1")
TRIES = 5
OUT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "tool_choice_check.json"

# question, expected tool (None = answer directly), text the arguments must contain
CASES = [
    ("What is the current price of Apple stock?", "get_stock_price", ["aapl", "apple"]),
    ("How much is one share of NVDA right now?", "get_stock_price", ["nvda", "nvidia"]),
    ("What is Bitcoin trading at?", "get_crypto_price", ["btc", "bitcoin"]),
    ("Give me the price of Ethereum in dollars.", "get_crypto_price", ["eth"]),
    ("Show the price history of Tesla stock over the last 6 months.", "get_stock_history", ["6mo"]),
    ("Chart Microsoft shares for the past year.", "get_stock_history", ["1y", "12mo"]),
    ("Search my documents for the refund policy.", "query_knowledge_base", ["refund"]),
    ("How many documents are in the knowledge base?", "get_knowledge_base_stats", [""]),
    ("Hello, how are you?", None, []),
    ("What is the capital of France?", None, []),
]


def used_values(arguments):
    """The values a tool would receive. Parsed, because a repeated key silently keeps only the last value."""
    try:
        return " ".join(str(v) for v in json.loads(arguments).values()).lower()
    except (json.JSONDecodeError, AttributeError):
        return "\0"


def main():
    model = sys.argv[1]
    tools = get_all_tools(["financial", "rag"])
    rows = []
    for question, expected, needles in [case for case in CASES for _ in range(TRIES)]:
        reply = requests.post(f"{API}/chat/completions", timeout=120, json={
            "model": model, "messages": [{"role": "user", "content": question}],
            "tools": tools, "tool_choice": "auto", "temperature": 0.7, "max_tokens": 200}).json()
        calls = [(c["function"]["name"], c["function"]["arguments"])
                 for c in reply["choices"][0]["message"].get("tool_calls") or []]
        right_tool = {name for name, _ in calls} == ({expected} if expected else set())
        right_args = right_tool and all(any(n in used_values(args) for n in needles) for _, args in calls)
        rows.append({"question": question, "expected": expected, "calls": calls,
                     "right_tool": right_tool, "right_arguments": right_args})
        print("ok  " if right_args else "MISS", question, calls)
    record = {"measured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
              "source": "tests/tool_choice_check.py", "model": model, "tools_offered": len(tools),
              "conditions": f"{platform.system()} {platform.machine()}, temperature 0.7 (the panel default), no system prompt",
              "right_tool": sum(r["right_tool"] for r in rows), "right_arguments": sum(r["right_arguments"] for r in rows),
              "answers": len(rows), "rows": rows}
    records = json.loads(OUT.read_text()) if OUT.exists() else []
    OUT.write_text(json.dumps(records + [record], indent=1) + "\n")
    print(f'{record["right_tool"]}/{len(rows)} right tool, {record["right_arguments"]}/{len(rows)} right tool and arguments')


if __name__ == "__main__":
    main()

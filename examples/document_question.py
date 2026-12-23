#!/usr/bin/env python3
"""Ask a question about your own files. The model asks for a search, this script runs it, and the model answers from the passages.

    PYTHONPATH=. poetry run python examples/document_question.py "Why did saying hi trigger a tool?" docs/BUG_FIXES.md

Files are added to ./chroma_db on every run, so leave them out once they are in. Prints one JSON record.
"""
import datetime
import json
import os
import sys

import requests

from server.tools.registry import execute_tool, get_all_tools

API = os.getenv("OPENAI_API_BASE", "http://localhost:7007/v1")
MODEL = os.getenv("DEFAULT_MODEL", "mlx-community/Qwen2.5-1.5B-Instruct-4bit")
SEARCH = [tool for tool in get_all_tools(["rag"]) if tool["function"]["name"] == "query_knowledge_base"]
SYSTEM = "Search the user's documents before you answer. Answer in one sentence, using only the passages found."


def ask(messages, **extra):
    reply = requests.post(f"{API}/chat/completions", timeout=120, json={
        "model": MODEL, "messages": messages, "temperature": 0.1, "max_tokens": 200, **extra})
    reply.raise_for_status()
    return reply.json()["choices"][0]["message"]


def main():
    question, files = sys.argv[1], sys.argv[2:]
    added = [json.loads(execute_tool("ingest_document", {"file_path": path})) for path in files]
    if failed := [result["error"] for result in added if not result["success"]]:
        sys.exit("\n".join(failed))

    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    # "required" because a small model often skips the search and invents an answer
    calls = ask(messages, tools=SEARCH, tool_choice="required").get("tool_calls") or []
    if [call["function"]["name"] for call in calls] != ["query_knowledge_base"]:  # it may only search, never add or clear
        sys.exit(f"No answer: expected one search, the model sent {calls}")
    call = calls[0]
    result = json.loads(execute_tool("query_knowledge_base", json.loads(call["function"]["arguments"])))
    if not result.get("results"):
        sys.exit(f"No answer: the search found nothing. {result.get('error', '')}")

    messages += [{"role": "assistant", "content": None, "tool_calls": calls},
                 # the search returns a dict, and the server only accepts text
                 {"role": "tool", "tool_call_id": call["id"], "name": "query_knowledge_base", "content": json.dumps(result)}]
    print(json.dumps({
        "measured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "source": "examples/document_question.py", "model": MODEL, "question": question, "added": added,
        "tool_call": call["function"],
        "passages": [{"source": hit["metadata"].get("source_file"), "text": hit["content"]} for hit in result["results"]],
        "answer": ask(messages)["content"]}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()

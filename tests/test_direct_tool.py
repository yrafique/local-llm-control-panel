#!/usr/bin/env python3
"""
Direct tool testing - bypasses the model.
Runs the tools themselves and checks the results.
"""

import json

import pytest

from server.tools.calculator import calculate
from server.tools.registry import execute_tool, get_all_tools


def test_calculator():
    result = calculate("sqrt(144) + 2**3")
    assert result["success"] and result["result"] == 20
    assert not calculate("1 +")["success"]


def test_web_search():
    """Uses the network."""
    result = json.loads(execute_tool("search_web", {"query": "MLX framework Apple Silicon", "max_results": 3}))
    if result.get("status") != "success" or not result.get("results"):
        pytest.skip(f"The search service gave no results: {result}")
    assert all(hit["url"].startswith("http") for hit in result["results"])


def test_every_tool_returns_text():
    """The model server refuses a chat message whose content is not text (error 422)."""
    documents = get_all_tools(["rag"])  # these would touch the real database: tests/test_rag.py covers them
    for tool in get_all_tools():
        name = tool["function"]["name"]
        if tool in documents:
            continue
        result = execute_tool(name, {"unexpected": "argument"})
        assert isinstance(result, str), name
        json.loads(result)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

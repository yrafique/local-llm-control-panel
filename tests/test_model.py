#!/usr/bin/env python3
"""Quick test to verify that the model answers."""

import os

import pytest
import requests

API = os.getenv("OPENAI_API_BASE", "http://localhost:7007/v1")


def test_model_answers():
    """Needs the model server."""
    model = requests.get(f"{API}/models", timeout=5).json()["data"][0]["id"]
    response = requests.post(f"{API}/chat/completions", timeout=120, json={
        "model": model,
        "messages": [{"role": "user", "content": "Say hello in a friendly way"}],
        "max_tokens": 50,
        "temperature": 0.01  # the server reads 0 as "not set"
    })
    assert response.status_code == 200, response.text
    data = response.json()
    print(f"{model}: {data['choices'][0]['message']['content']} ({data['usage']['total_tokens']} tokens)")
    assert "hello" in data["choices"][0]["message"]["content"].lower()


if __name__ == "__main__":
    pytest.main([__file__, "-s"])

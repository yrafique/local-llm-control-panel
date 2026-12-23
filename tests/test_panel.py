"""Tests for the control panel's own controls, without a browser or a model: the requests are recorded, not sent."""

import json
from pathlib import Path

import pytest
import requests
from streamlit.testing.v1 import AppTest

PANEL = str(Path(__file__).parent.parent / "ui/ControlPanel.py")


class Reply:
    status_code = 200

    def __init__(self, data):
        self.data = data
        self.text = json.dumps(data)

    def json(self):
        return self.data


def message(content=None, tool=None, arguments=None):
    calls = [{"id": "1", "type": "function", "function": {"name": tool, "arguments": json.dumps(arguments)}}] if tool else None
    return {"choices": [{"message": {"role": "assistant", "content": content, "tool_calls": calls}}], "usage": {}}


@pytest.fixture
def panel(monkeypatch):
    """The panel, with `sent` holding every chat request, `replies` the answers to give, and `searches` the document tool calls."""
    from server.tools import rag
    sent, replies, searches = [], [], []
    monkeypatch.setattr(requests, "get", lambda *a, **k: Reply({"data": [{"id": "test-model"}]}))
    monkeypatch.setattr(requests, "post", lambda url, json, **k: (sent.append(json), Reply(replies.pop(0)))[1])
    monkeypatch.setattr(rag, "execute_rag_tool", lambda name, args: (searches.append((name, args)), json.dumps({"success": True, "results": []}))[1])
    app = AppTest.from_file(PANEL, default_timeout=60).run()
    app.sent, app.replies, app.searches = sent, replies, searches
    find(app.toggle, "Live Streaming").set_value(False)
    return app


def find(widgets, label):
    return next(w for w in widgets if label in w.label)


def test_settings_reach_the_model(panel):
    find(panel.slider, "Temperature").set_value(0.2)
    find(panel.slider, "Top-p").set_value(0.5)
    find(panel.number_input, "Max Tokens").set_value(77)
    panel.run()
    find(panel.button, "Clear Chat").click().run()  # must not reset the settings
    panel.replies.append(message("Hello"))
    panel.chat_input[0].set_value("Hi").run()
    assert not panel.exception
    assert {k: panel.sent[0][k] for k in ("temperature", "top_p", "max_tokens")} == {"temperature": 0.2, "top_p": 0.5, "max_tokens": 77}


def test_zero_is_not_sent_as_zero(panel):
    """mlx-omni-server reads 0 as "not set" and uses 1.0 instead."""
    find(panel.slider, "Temperature").set_value(0.0)
    find(panel.slider, "Top-p").set_value(0.0)
    panel.run()
    panel.replies.append(message("Hello"))
    panel.chat_input[0].set_value("Hi").run()
    assert 0 < panel.sent[0]["temperature"] <= 0.01 and 0 < panel.sent[0]["top_p"] <= 0.01


@pytest.mark.parametrize("use_mmr", [True, False])
def test_mmr_switch_and_document_question(panel, use_mmr):
    find(panel.toggle, "RAG").set_value(True).run()
    find(panel.toggle, "MMR").set_value(use_mmr).run()
    panel.replies += [message(tool="query_knowledge_base", arguments={"query": "opening hours", "use_mmr": not use_mmr, "k": 1}), message("At nine.")]
    panel.chat_input[0].set_value("When do you open?").run()
    assert panel.searches == [("query_knowledge_base", {"query": "opening hours", "use_mmr": use_mmr})]
    assert [t["function"]["name"] for t in panel.sent[0]["tools"]] == ["query_knowledge_base"]
    assert all(m["content"] is None or isinstance(m["content"], str) for m in panel.sent[1]["messages"])
    assert panel.session_state["messages"][-1]["content"] == "At nine."


def test_document_answer_is_shown_with_enhanced_web_search_on(panel):
    find(panel.toggle, "Web Search").set_value(True)
    find(panel.toggle, "RAG").set_value(True).run()
    panel.replies += [message(tool="query_knowledge_base", arguments={"query": "opening hours"}), message("At nine.")]
    panel.chat_input[0].set_value("When do you open?").run()
    assert panel.session_state["messages"][-1]["content"] == "At nine."


def test_a_tool_that_is_switched_off_does_not_run(panel):
    panel.replies += [message(tool="clear_knowledge_base", arguments={}), message("I cannot do that.")]
    panel.chat_input[0].set_value("Clear everything").run()
    assert panel.searches == []
    assert "not available" in panel.sent[1]["messages"][-1]["content"]


def test_clear_needs_two_clicks(panel):
    find(panel.toggle, "RAG").set_value(True).run()
    find(panel.button, "Clear All Documents").click().run()
    assert panel.searches == []
    find(panel.button, "Confirm Clear").click().run()
    assert panel.searches == [("clear_knowledge_base", {})]
    panel.run()
    assert not any("Confirm Clear" in b.label for b in panel.button)

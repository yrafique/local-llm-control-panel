#!/usr/bin/env python3
"""Ask the panel's chat 50 questions about five sample documents and score the answers.

    PYTHONPATH=. poetry run python tests/document_question_check.py "note about this run"

Needs the model server. It runs ui/ControlPanel.py itself, without a browser: RAG switched on, one new chat per question,
temperature 0.7, 512 tokens, top-p 0.95. The documents go into a temporary database, so yours is not touched.
Appends one record to docs/document_question_check.json. Questions and expected answers: tests/document_questions.json.
40 can be answered from the documents and 10 cannot. 30 were used while tuning; 20 were held out.

Pass rules, fixed before any tuning:
- Can be answered: the answer contains one accepted wording from every group.
- Cannot be answered: the answer says so, in one of the wordings in SAYS_NO.
- An error, a warning or no answer fails.
Before comparing, text is put in lower case, and commas and Markdown marks are removed.
Accepted wordings must stand alone: "8" does not match "18" or "8:30".
"""
import datetime
import json
import os
import pathlib
import platform
import re
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
QUESTIONS = json.loads((ROOT / "tests/document_questions.json").read_text())
DOCUMENTS = sorted((ROOT / "tests/documents").iterdir())
OUT = ROOT / "docs/document_question_check.json"
SETTINGS = {"temperature": 0.7, "max_tokens": 512, "top_p": 0.95}
SAYS_NO = re.compile(
    r"\b(does|do|did|is|are|was)(n't| not) (\w+ )?(mention|say|specif|contain|provide|state|include|cover|give|list|have|know|available|found)"
    r"|\bnot (\w+ )?(mentioned|specified|stated|provided|included|listed|covered|found|available|given)"
    r"|\bno (\w+ )?(information|mention|details?|record|answer|data)\b"
    r"|\b(cannot|can't|could not|couldn't|unable to|not able to) (\w+ )?(find|answer|determine|provide|locate|tell)")


def plain(text):
    text = text.lower().replace("’", "'").replace("–", "-")
    return re.sub(r"\s+", " ", re.sub(r"[*_`,]", "", text))


def passes(question, answer):
    """The whole scoring rule."""
    answer = plain(answer)
    if not answer.strip():
        return False
    if question["accept"] is None:
        return bool(SAYS_NO.search(answer))
    # the end is left open after a letter ("8 lit" for "litres"), but closed after a digit
    return all(any(re.search(r"(?<![\w.:])" + re.escape(plain(w)) + (r"(?!\w|[.:]\d)" if w[-1].isdigit() else ""), answer) for w in group)
               for group in question["accept"])


def ask(question):
    """One new chat in the real panel. Returns what the user would see, and what was looked up."""
    from streamlit.testing.v1 import AppTest
    panel = AppTest.from_file(str(ROOT / "ui/ControlPanel.py"), default_timeout=300).run()
    next(t for t in panel.toggle if "RAG" in t.label).set_value(True)
    for slider in panel.slider:
        slider.set_value(SETTINGS["temperature" if "Temperature" in slider.label else "top_p"])
    next(n for n in panel.number_input if "Max Tokens" in n.label).set_value(SETTINGS["max_tokens"])
    panel.run()
    panel.chat_input[0].set_value(question).run()
    messages = panel.session_state["messages"]
    calls = [c["function"] for m in messages for c in m.get("tool_calls") or []]
    results = [m["content"] for m in messages if m["role"] == "tool"]
    problems = [e.value for e in (*panel.error, *panel.warning, *panel.exception)]
    answer = messages[-1]["content"] if messages[-1]["role"] == "assistant" and not problems else ""
    return {"tool_calls": calls, "tool_results": results, "problems": problems, "answer": answer or ""}


def score(rows):
    return {"right": sum(r["pass"] for r in rows), "of": len(rows)}


def main():
    note = sys.argv[1]
    sys.path.insert(0, str(ROOT))
    os.chdir(tempfile.mkdtemp())  # ./chroma_db goes here
    from server.tools.rag import get_rag_manager
    rag = get_rag_manager()
    chunks = sum(rag.ingest_file(str(path))["chunks"] for path in DOCUMENTS)
    model, rows, start = None, [], time.time()
    for question in QUESTIONS:
        seen = ask(question["question"])
        found = question["evidence"] and any(plain(question["evidence"]) in plain(json.dumps(json.loads(r), ensure_ascii=False).replace("\\n", " "))
                                             for r in seen["tool_results"])
        rows.append({"id": question["id"], "set": question["set"], "can_be_answered": question["accept"] is not None, "question": question["question"],
                     "expected": question["accept"] or "says it is not in the documents", "evidence_found": found, **seen, "pass": passes(question, seen["answer"])})
        print("ok  " if rows[-1]["pass"] else "MISS", question["id"], question["question"], "->", (seen["answer"] or str(seen["problems"]))[:140].replace("\n", " "), flush=True)
    import requests
    model = requests.get("http://127.0.0.1:7007/v1/models", timeout=10).json()["data"][0]["id"]
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()
    record = {"measured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "source": "tests/document_question_check.py",
              "note": note, "commit": git("rev-parse", "--short", "HEAD"), "uncommitted_code": bool(git("status", "--porcelain", "server", "ui")),
              "model": model, "settings": SETTINGS, "conditions": f"{platform.system()} {platform.machine()}, one try per question", "seconds": round(time.time() - start),
              "passages_stored": chunks, "score": {
                  "all": score(rows), "tuning": score([r for r in rows if r["set"] == "tuning"]), "held out": score([r for r in rows if r["set"] == "held out"]),
                  "can be answered": score([r for r in rows if r["can_be_answered"]]), "cannot be answered": score([r for r in rows if not r["can_be_answered"]]),
                  "right passage found": {"right": sum(bool(r["evidence_found"]) for r in rows), "of": sum(r["can_be_answered"] for r in rows)}},
              "rows": rows}
    records = json.loads(OUT.read_text()) if OUT.exists() else []
    OUT.write_text(json.dumps(records + [record], indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(record["score"]))


if __name__ == "__main__":
    main()

"""Record the document search shown in the README: seven real runs, and a 2-D map of the stored passages.

    PYTHONPATH=. poetry run python docs/assets/document_map.py     (server running, no ./chroma_db yet)

Writes docs/document_question_runs.json. "right" is a person's judgement, added by hand after reading each answer.
"""
import json
import pathlib
import subprocess
import sys

import numpy as np

FILES = ["docs/BUG_FIXES.md", "docs/CONFIGURATION_GUIDE.md", "docs/VOICE_TRANSCRIPTION_GUIDE.md", "docs/LARGER_MODELS.md"]
QUESTIONS = ["What is the default API port?", "How do I change the port?", "Why did web search fail with a type error?",
             "What made the whole panel crash on some questions?", "Why did saying hi trigger a tool?",
             "Which model size suits 16 GB of memory?", "Is Apple a buy or sell went to web search. Why?"]
OUT = pathlib.Path("docs/document_question_runs.json")

assert not pathlib.Path("chroma_db").exists(), "move ./chroma_db away first, or the passages are counted twice"
runs = []
for number, question in enumerate(QUESTIONS):
    command = [sys.executable, "examples/document_question.py", question] + (FILES if number == 0 else [])
    runs.append(json.loads(subprocess.run(command, capture_output=True, text=True, check=True).stdout))

from server.tools.rag import get_rag_manager  # noqa: E402  imported late so that the first run creates the database

rag = get_rag_manager()
stored = rag.vector_store._collection.get(include=["embeddings", "documents", "metadatas"])
query = json.loads(runs[0]["tool_call"]["arguments"])["query"]
vectors = np.vstack([stored["embeddings"], rag.embeddings.embed_query(query)])
centred = vectors - vectors.mean(0)
u, s, _ = np.linalg.svd(centred, full_matrices=False)
embedder = rag.embeddings.client  # the SentenceTransformer: text beyond max_seq_length is ignored
too_long = sum(len(embedder.tokenizer(d)["input_ids"]) > embedder.max_seq_length for d in stored["documents"])
xy = np.round(u[:, :2] * s[:2], 4).tolist()
OUT.write_text(json.dumps({
    "conditions": "mlx-omni-server 0.3.4, Apple M2 Pro 16 GB, temperature 0.1, one try per question, MMR search over four files from docs/",
    "map": {"method": "principal components 1 and 2 of the all-MiniLM-L6-v2 vectors",
            "variance_shown": round(float((s[:2] ** 2).sum() / (s ** 2).sum()), 3),
            "token_limit": embedder.max_seq_length, "passages_over_limit": too_long,
            "query": {"text": query, "xy": xy[-1]},
            "passages": [{"source": m["source_file"], "characters": len(d), "xy": p, "start": d[:60]}
                         for m, d, p in zip(stored["metadatas"], stored["documents"], xy)]},
    "runs": runs}, indent=1, ensure_ascii=False) + "\n")

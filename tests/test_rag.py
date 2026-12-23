"""Tests for document search. They use a temporary database, not yours."""

import json
from pathlib import Path

import pytest
from youtube_transcript_api import FetchedTranscript, FetchedTranscriptSnippet, RequestBlocked

from server.tools import rag

DOCUMENTS = sorted((Path(__file__).parent / "documents").iterdir())


@pytest.fixture
def manager(tmp_path, monkeypatch):
    manager = rag.RAGManager(persist_directory=str(tmp_path / "db"))
    monkeypatch.setattr(rag, "_rag_manager", manager)
    return manager


def run(name, **arguments):
    """The result must be text: the model server refuses anything else with error 422."""
    result = rag.execute_rag_tool(name, arguments)
    assert isinstance(result, str)
    return json.loads(result)


@pytest.mark.parametrize("use_mmr", [True, False])
def test_document_search(manager, use_mmr):
    for path in DOCUMENTS:
        assert run("ingest_document", file_path=str(path))["success"]
    found = run("query_knowledge_base", query="How long are films lent for?", use_mmr=use_mmr)
    assert found["search_method"] == ("mmr" if use_mmr else "similarity")
    assert any("lent for 7 days" in hit["content"] for hit in found["results"])


def test_clear(manager):
    run("ingest_document", file_path=str(DOCUMENTS[0]))
    assert run("get_knowledge_base_stats")["document_count"] > 0
    assert run("clear_knowledge_base")["success"]
    assert run("get_knowledge_base_stats")["document_count"] == 0


def test_passages_for_the_model(manager):
    search = lambda: rag.passages_as_text(rag.execute_rag_tool("query_knowledge_base", {"query": "films"}))
    assert search().startswith("No documents are stored")
    run("ingest_document", file_path=str(DOCUMENTS[3]))
    assert search().startswith("From library_handbook.md:\n")
    failed = json.dumps({"success": False, "error": "disk full"})
    assert rag.passages_as_text(failed) == failed


def test_errors_are_text_too(manager):
    assert not run("ingest_document", file_path="missing.txt")["success"]
    assert not run("no_such_tool")["success"]


def test_no_passage_is_longer_than_the_embedding_model_reads(manager):
    model = manager.embeddings.client
    text = (Path(__file__).parent.parent / "docs/COMPREHENSIVE_FEATURES.md").read_text()
    passages = manager.text_splitter.split_text(text)
    assert len(passages) > 5
    assert max(len(model.tokenizer(p)["input_ids"]) for p in passages) <= model.max_seq_length


def test_youtube_transcript_is_added(manager, monkeypatch):
    seen = []

    class FakeApi:
        def fetch(self, video_id):
            seen.append(video_id)
            lines = [FetchedTranscriptSnippet("The kettle is", 0, 1), FetchedTranscriptSnippet("under the stairs.", 1, 1)]
            return FetchedTranscript(lines, video_id, "English", "en", False)

    monkeypatch.setattr(rag, "YouTubeTranscriptApi", FakeApi)
    added = run("ingest_youtube", youtube_url="https://www.youtube.com/watch?v=abcdefghijk&t=5")
    assert added["success"] and seen == ["abcdefghijk"]
    found = run("query_knowledge_base", query="Where is the kettle?")["results"][0]
    assert found["content"] == "The kettle is under the stairs."
    assert found["metadata"]["video_id"] == "abcdefghijk"


def test_youtube_refusal_is_explained(manager, monkeypatch):
    def refuse(self, video_id):
        raise RequestBlocked(video_id)

    monkeypatch.setattr(rag.YouTubeTranscriptApi, "fetch", refuse)
    assert "refused" in run("ingest_youtube", youtube_url="https://youtu.be/abcdefghijk")["error"]


def test_the_installed_youtube_library_has_the_call_we_use():
    assert callable(rag.YouTubeTranscriptApi().fetch)

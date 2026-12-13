from langchain_core.documents import Document

from src import pipeline as module


def test_ask_passes_retrieved_chunks_to_generate(monkeypatch):
    hit = Document(page_content="text", metadata={"doc_id": "x"})
    monkeypatch.setattr(module, "retrieve", lambda q, chunks: [hit])
    monkeypatch.setattr(module, "generate", lambda q, hits: {"answer": "a", "sources": [h.metadata["doc_id"] for h in hits]})

    assert module.ask("q", []) == {"answer": "a", "sources": ["x"], "contexts": ["text"]}

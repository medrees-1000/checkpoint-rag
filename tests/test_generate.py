from types import SimpleNamespace

from langchain_core.documents import Document

from src import generate as module


def test_generate_sends_context_and_question_and_lists_each_source_once(monkeypatch):
    sent = []

    class FakeChat:
        def __init__(self, **kwargs):
            pass

        def invoke(self, messages):
            sent.append(str(messages))
            return SimpleNamespace(content="No.", text="No.")

    monkeypatch.setattr(module, "ChatOpenAI", FakeChat)
    chunks = [Document(page_content=t, metadata={"doc_id": d}) for t, d in [("aaa", "x"), ("bbb", "y"), ("ccc", "x")]]

    assert module.generate("Refund?", chunks) == {"answer": "No.", "sources": ["x", "y"]}
    assert "Refund?" in sent[0] and "ccc" in sent[0]


def test_generate_without_chunks_does_not_call_the_model(monkeypatch):
    monkeypatch.setattr(module, "ChatOpenAI", None)
    assert module.generate("Refund?", [])["sources"] == []

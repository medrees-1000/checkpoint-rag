from langchain_core.documents import Document

from src import retrieve as module
from src.retrieve import merge_rrf, tokenize


def test_tokenize_lowercases_and_splits_on_punctuation():
    assert tokenize("Fix for HX-1156? 429s") == ["fix", "for", "hx", "1156", "429s"]


def test_merge_rrf_rewards_chunks_near_the_top_of_both_lists():
    a, b, c = (Document(page_content=i, id=i) for i in "abc")
    merged = merge_rrf([[a, c, b], [b, a, c]], k=2)
    assert [d.id for d in merged] == ["a", "b"]


def test_retrieve_merges_candidates_from_both_searches(monkeypatch):
    a, b, c = (Document(page_content=i, id=i) for i in "abc")
    asked = []
    monkeypatch.setattr(module, "RETRIEVAL_MODE", "hybrid")
    monkeypatch.setattr(module, "semantic_search", lambda q, k: asked.append(k) or [a, b])
    monkeypatch.setattr(module, "keyword_search", lambda q, chunks, k: asked.append(k) or [c, b])
    assert [d.id for d in module.retrieve("q", [a, b, c], k=1)] == ["b"]
    assert asked == [module.CANDIDATES, module.CANDIDATES]


def test_retrieve_semantic_mode_skips_keyword_search(monkeypatch):
    a = Document(page_content="a", id="a")
    monkeypatch.setattr(module, "RETRIEVAL_MODE", "semantic")
    monkeypatch.setattr(module, "semantic_search", lambda q, k: [a])
    monkeypatch.setattr(module, "keyword_search", None)
    assert module.retrieve("q", [], k=1) == [a]

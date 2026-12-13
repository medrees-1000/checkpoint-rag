from langchain_core.documents import Document

from src.retrieve import merge_rrf, tokenize


def test_tokenize_lowercases_and_splits_on_punctuation():
    assert tokenize("Fix for HX-1156? 429s") == ["fix", "for", "hx", "1156", "429s"]


def test_merge_rrf_rewards_chunks_near_the_top_of_both_lists():
    a, b, c = (Document(page_content=i, id=i) for i in "abc")
    merged = merge_rrf([[a, c, b], [b, a, c]], k=2)
    assert [d.id for d in merged] == ["a", "b"]

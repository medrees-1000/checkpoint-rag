from src.retrieve import tokenize


def test_tokenize_lowercases_and_splits_on_punctuation():
    assert tokenize("Fix for HX-1156? 429s") == ["fix", "for", "hx", "1156", "429s"]

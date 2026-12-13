"""Compare retrieval methods on evals/my_questions.txt: hit rate@5 and MRR."""

from pathlib import Path

from dotenv import load_dotenv

from src import retrieve

K = 5  # shortcut: placeholder, rerun once k is decided


def rank_of(expected: str, chunks: list) -> int | None:
    """1-based position of the first chunk from the expected document."""
    docs = [c.metadata["doc_id"] for c in chunks]
    return docs.index(expected) + 1 if expected in docs else None


def main() -> None:
    load_dotenv()
    lines = Path("evals/my_questions.txt").read_text().splitlines()
    cases = [line.split(" | ") for line in lines if line.strip()]
    chunks = retrieve.load_chunks()

    def report(name, search):
        ranks = [rank_of(doc, search(question)) for question, doc in cases]
        hit = sum(r is not None for r in ranks) / len(ranks)
        mrr = sum(1 / r for r in ranks if r) / len(ranks)
        print(f"{name:24} hit@{K}={hit:.2f} MRR={mrr:.2f} ranks={ranks}")

    report("semantic", lambda q: retrieve.semantic_search(q, K))
    report("keyword", lambda q: retrieve.keyword_search(q, chunks, K))


if __name__ == "__main__":
    main()

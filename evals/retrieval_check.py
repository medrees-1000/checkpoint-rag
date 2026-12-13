"""Compare retrieval methods on my question files: hit rate@5 and MRR."""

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
    files = ["evals/my_questions.txt", "evals/my_code_questions.txt"]
    sets = {f: [ln.split(" | ") for ln in Path(f).read_text().splitlines() if ln] for f in files}
    sets["all"] = sets[files[0]] + sets[files[1]]
    chunks = retrieve.load_chunks()

    methods = {
        "semantic": lambda q: retrieve.semantic_search(q, K),
        "keyword": lambda q: retrieve.keyword_search(q, chunks, K),
        "hybrid": lambda q: retrieve.merge_rrf(
            [
                retrieve.semantic_search(q, retrieve.CANDIDATES),
                retrieve.keyword_search(q, chunks, retrieve.CANDIDATES),
            ],
            K,
        ),
    }
    for set_name, cases in sets.items():
        print(f"== {set_name} ({len(cases)} questions)")
        for name, search in methods.items():
            ranks = [rank_of(doc, search(question)) for question, doc in cases]
            hit = sum(r is not None for r in ranks) / len(ranks)
            mrr = sum(1 / r for r in ranks if r) / len(ranks)
            print(f"{name:10} hit@{K}={hit:.2f} MRR={mrr:.2f} ranks={ranks}")


if __name__ == "__main__":
    main()

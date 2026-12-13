"""Ask a question end to end: retrieve chunks, then answer from them."""

import sys

from dotenv import load_dotenv
from langchain_core.documents import Document

from src.generate import generate
from src.retrieve import load_chunks, retrieve


def ask(question: str, chunks: list[Document]) -> dict:
    """Return the answer, its sources and the chunk texts (the evals need those)."""
    hits = retrieve(question, chunks)
    return {**generate(question, hits), "contexts": [h.page_content for h in hits]}


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit('Usage: uv run python -m src.pipeline "your question"')
    load_dotenv()
    result = ask(sys.argv[1], load_chunks())
    print(result["answer"])
    print("\nDocuments consulted:", *result["sources"], sep="\n  ")


if __name__ == "__main__":
    main()

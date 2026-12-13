"""Answer a question from retrieved chunks only."""

from langchain_core.documents import Document
from langchain_openai import ChatOpenAI

GENERATION_MODEL = "gpt-6-luna"  # same model as src/transcribe.py


def format_context(chunks: list[Document]) -> str:
    """Join the chunks into one block, each labelled with its doc ID."""
    return "\n\n".join(f"[{c.metadata['doc_id']}]\n{c.page_content}" for c in chunks)


def generate(question: str, chunks: list[Document]) -> dict:
    """Answer the question using only the chunks.

    Returns:
        {"answer": str, "sources": doc IDs of the chunks given to the model}
    """
    if not chunks:
        return {"answer": "I don't know: no documents were found.", "sources": []}

    system = (
        "Answer the user's question using only facts supported by the provided context. "
        "Answer what the context supports, explicitly state what the context does not cover, "
        "and do not invent or assume facts beyond the context."
    )
    
    context = format_context(chunks)
    messages = [
        ("system", system),
        ("user", f"Context:\n{context}\n\nQuestion: {question}"),
    ]
    
    llm = ChatOpenAI(model=GENERATION_MODEL)
    response = llm.invoke(messages)
    
    answer = response.text.strip()

    seen: set[str] = set()
    sources: list[str] = []
    
    for chunk in chunks:
        doc_id = chunk.metadata["doc_id"]
        if doc_id not in seen:
            seen.add(doc_id)
            sources.append(doc_id)
            
            
    return {"answer": answer, "sources": sources}


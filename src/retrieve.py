"""Hybrid retrieval: semantic and keyword search, merged with Reciprocal Rank Fusion."""

import os
import re
from pathlib import Path

from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from pinecone import Pinecone
from rank_bm25 import BM25Okapi

from src.ingest import EMBEDDING_MODEL, load_corpus, make_ids


def semantic_search(question: str, k: int) -> list[Document]:
    """Return the k chunks closest in meaning to the question.

    Args:
        question: The user's question, unchanged.
        k: How many chunks to return.

    Returns:
        Chunks from the Pinecone index, best first. Each has an id
        ("<doc_id>#<position>") and metadata["doc_id"].
    """

    index_name = os.environ.get("PINECONE_INDEX_NAME")
    if not index_name:
        raise ValueError("PINECONE_INDEX_NAME environment variable is not set.")
    
    client = Pinecone()
    index = client.Index(index_name)
    
    embeddings = OpenAIEmbeddings(model=EMBEDDING_MODEL)
    vectore_store = PineconeVectorStore(index=index, embedding=embeddings)
   
    return vectore_store.similarity_search(question, k=k)


def tokenize(text: str) -> list[str]:
    """Split text into lowercase words and numbers: "HX-1156?" -> ["hx", "1156"]."""
    return re.findall(r"[a-z0-9]+", text.lower())


def load_chunks(corpus: Path = Path("corpus")) -> list[Document]:
    """Load the same chunks as ingest, with the same ids as in Pinecone."""
    chunks = load_corpus(corpus)
    for chunk, chunk_id in zip(chunks, make_ids(chunks)):
        chunk.id = chunk_id
    return chunks


def keyword_search(question: str, chunks: list[Document], k: int) -> list[Document]:
    """Return up to k chunks that best match the question's words (BM25).

    Args:
        question: The user's question, unchanged.
        chunks: All chunks, from load_chunks().
        k: The most chunks to return.

    Returns:
        Chunks with a score above zero, best first.
    """
    
    if not chunks or k <= 0:
        return []
    
    tokenized_corpus = [tokenize((chunk.page_content)) for chunk in chunks]
    bm25 = BM25Okapi(tokenized_corpus)
    
    scores = bm25.get_scores(tokenize(question))
    positive_paire = [(chunk, score) for chunk, score in zip(chunks, scores) if score > 0]
    ranked_pair = sorted(positive_paire, key=lambda pair: pair[1], reverse=True)

    return [chunk for chunk, _ in ranked_pair[:k]]


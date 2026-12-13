"""Hybrid retrieval: semantic and keyword search, merged with Reciprocal Rank Fusion."""

import os
import re
from pathlib import Path

from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from pinecone import Pinecone
from rank_bm25 import BM25Okapi
from collections import defaultdict 

from src.ingest import EMBEDDING_MODEL, load_corpus, make_ids

# "semantic" or "hybrid". Semantic won on 15 questions (DECISIONS.md 8).
RETRIEVAL_MODE = "semantic"
RRF_CONSTANT = 60  # conventional value; softens the lead of 1st place
CANDIDATES = 20  # how many chunks each search hands to the merge
TOP_K = 5  # how many merged chunks go to the LLM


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



def merge_rrf(rankings: list[list[Document]], k: int) -> list[Document]:
    """Merge ranked lists with Reciprocal Rank Fusion.

    A chunk earns 1 / (RRF_CONSTANT + position) from every list it is in,
    where the first position is 1.

    Args:
        rankings: Ranked lists of chunks, each best first. Chunks have an id.
        k: How many merged chunks to return.

    Returns:
        Up to k chunks, each appearing once, highest total first.
    """

    if not rankings or k <= 0:
        return []
    
    scores_by_id = defaultdict(float)
    docs_by_id: dict[str, Document] = {}
    
    for ranking in rankings:
        for rank, doc in enumerate(ranking, start=1):
            if doc.id is None:
                raise ValueError(f"Chunk has no id: {doc.metadata}")
            docs_by_id.setdefault(doc.id, doc)
            scores_by_id[doc.id] += 1.0 / (RRF_CONSTANT + rank)

    ranked_items = sorted(scores_by_id.items(), key=lambda item: item[1], reverse=True)

    return [docs_by_id[doc_id] for doc_id, _ in ranked_items[:k]]


def retrieve(question: str, chunks: list[Document], k: int = TOP_K) -> list[Document]:
    """Return the k best chunks for the question, as RETRIEVAL_MODE says.

    Args:
        question: The user's question, unchanged.
        chunks: All chunks, from load_chunks(). Keyword search needs them.
        k: How many chunks to return.
    """
    if RETRIEVAL_MODE == "semantic":
        return semantic_search(question, k=k)
    if RETRIEVAL_MODE != "hybrid":
        raise ValueError(f"Unknown RETRIEVAL_MODE: {RETRIEVAL_MODE}")
    semantic_hits = semantic_search(question, k=CANDIDATES)
    keywords_hits = keyword_search(question, chunks, k=CANDIDATES)
    return merge_rrf([semantic_hits, keywords_hits], k=k)


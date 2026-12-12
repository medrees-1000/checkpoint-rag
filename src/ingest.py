import argparse
import hashlib
import os
import re
import sys
from pathlib import Path

from collections import Counter, defaultdict
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from langchain_text_splitters import MarkdownHeaderTextSplitter
from pinecone import Pinecone, ServerlessSpec
from pypdf import PdfReader

# Questions must be embedded with the same model as the chunks.
EMBEDDING_MODEL = "text-embedding-3-large"
EMBEDDING_DIMENSIONS = 3072


def chunk_markdown(text: str, doc_id: str) -> list[Document]:
    """Split one product doc into one chunk per heading.

    Args:
        text: The raw Markdown of the file.
        doc_id: Path relative to corpus/, e.g. "product-docs/api/rate-limits.md".

    Returns:
        Chunks whose text starts with the page title (and section heading, if
        there is one), with doc_id in each chunk's metadata.
    """
    headers_to_split_on = [("#", "Header 1"),("##", "Header 2"),("###", "Header 3"),]
    markdown_splitter = MarkdownHeaderTextSplitter(headers_to_split_on)
    md_header_splits = markdown_splitter.split_text(text)
    
    merged_splits: list[Document] = []
    pending_intro: Document | None = None
    
    for chunk in md_header_splits:
        is_intro = (
            "Header 1" in chunk.metadata
            and "Header 2" not in chunk.metadata
            and "Header 3" not in chunk.metadata
        )

        if is_intro:
            if pending_intro is not None:
                pending_intro.page_content = (
                    f"{pending_intro.page_content}\n\n{chunk.page_content}".strip()
                )
            else:
                pending_intro = chunk
            continue

        if pending_intro is not None:
            chunk.page_content = (
                f"{pending_intro.page_content}\n\n{chunk.page_content}".lstrip()
            )
            pending_intro = None

        merged_splits.append(chunk)

    if pending_intro is not None:
        merged_splits.append(pending_intro)
    
    for chunk in merged_splits:
        lines = []
        if "Header 1" in chunk.metadata:
            lines.append(f"# {chunk.metadata['Header 1']}")
        if "Header 2" in chunk.metadata:
            lines.append(f"## {chunk.metadata['Header 2']}")
        if "Header 3" in chunk.metadata:
            lines.append(f"### {chunk.metadata['Header 3']}")
        header_block = "\n".join(lines)
        if header_block:
            chunk.page_content = f"{header_block}\n{chunk.page_content}".lstrip()
            
        chunk.metadata["doc_id"] = doc_id
    return merged_splits


def load_ticket(html: str, doc_id: str) -> Document:
    """Turn one ticket page into a single chunk of clean text.

    Args:
        html: The raw HTML of the file.
        doc_id: Path relative to corpus/, e.g.
            "tickets/ticket-1156-api-rate-limit-confusion.html".

    Returns:
        One chunk starting with the ticket ID and title, then the conversation
        and resolution, with no CSS or markup, and doc_id in its metadata.
    """
    soup = BeautifulSoup(html, "html.parser")

    def text(node, class_name: str) -> str:
        return node.find(class_=class_name).get_text(" ", strip=True)

    ticket_id = text(soup, "ticket-id").removeprefix("TICKET ")
    title = soup.find("h1").get_text(" ", strip=True)

    lines = [f"{ticket_id}: {title}"]
    # Timestamps are left out: they add noise to the embedding.
    for message in soup.find_all(class_="message"):
        sender = text(message, "sender-name")
        role = text(message, "role-badge")
        lines.append(f"{sender} ({role}): {text(message, 'message-body')}")
    lines.append(soup.find(class_="resolution").get_text(" ", strip=True))

    return Document(page_content="\n\n".join(lines), metadata={"doc_id": doc_id})


def mark_headings(text: str) -> str:
    """Turn a runbook's plain text into Markdown: title as "#", ALL-CAPS lines as "##".

    Lines that are already Markdown headings are left as they are.
    """
    lines = [line.strip() for line in text.strip().splitlines()]
    if not lines[0].startswith("# "):
        lines[0] = f"# {lines[0]}"
    for i, line in enumerate(lines[1:], start=1):
        # "(in order of preference)" may be lowercase inside an ALL-CAPS heading.
        words = re.sub(r"\(.*?\)", "", line)
        if not line.startswith("#") and words.isupper() and len(line) < 60:
            lines[i] = f"## {line}"
    return "\n".join(lines)


def load_runbook(pdf_path: Path, doc_id: str, transcripts: Path) -> list[Document]:
    """Chunk one runbook by section, using its reviewed transcript if it is a scan.

    Raises:
        ValueError: If a scanned PDF has no transcript, or changed since review.
    """
    text = "\n".join(page.extract_text() for page in PdfReader(pdf_path).pages)
    if not text.strip():
        transcript = transcripts / Path(doc_id).with_suffix(".md")
        if not transcript.exists():
            raise ValueError(f"{doc_id} has no text: run src.transcribe and review it.")
        first_line, _, text = transcript.read_text().partition("\n")
        digest = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
        if digest not in first_line:
            raise ValueError(f"{doc_id} changed: delete {transcript}, transcribe and review.")
    return chunk_markdown(mark_headings(text), doc_id)


def load_corpus(corpus: Path, transcripts: Path = Path("transcripts")) -> list[Document]:
    """Load and chunk every product doc, runbook and ticket under corpus/."""
    chunks = []
    for path in sorted(corpus.glob("product-docs/**/*.md")):
        chunks += chunk_markdown(path.read_text(), path.relative_to(corpus).as_posix())
    for path in sorted(corpus.glob("runbooks/**/*.pdf")):
        chunks += load_runbook(path, path.relative_to(corpus).as_posix(), transcripts)
    for path in sorted(corpus.glob("tickets/*.html")):
        chunks.append(load_ticket(path.read_text(), path.relative_to(corpus).as_posix()))
    return chunks


def make_ids(chunks: list[Document]) -> list[str]:
    """Build one ID per chunk: "<doc_id>#<position within that document>".

    Returns:
        IDs in the same order as chunks, identical on every run.
    """
    # TODO 1: Keep a count of how many chunks you have seen for each doc_id.
    count = defaultdict(int)
    ids: list[str] = []

    for chunk in chunks:
        doc_id = chunk.metadata["doc_id"]
        pos = count[doc_id]
        count[doc_id] += 1
        ids.append(f"{doc_id}#{pos}")

    return ids


def store_chunks(chunks: list[Document], index_name: str) -> None:
    """Embed the chunks and make the Pinecone index hold exactly these.

    Creates the index if it is missing, overwrites chunks with the same ID and
    deletes any ID that is no longer produced.
    """

    client = Pinecone()
    if not client.has_index(index_name):
        client.create_index(
            name=index_name, 
            dimension=3072,
            metric="cosine",
            spec=ServerlessSpec(cloud='aws', region='us-east-1')
        )
    
    index = client.Index(index_name)
    embedding = OpenAIEmbeddings(model=EMBEDDING_MODEL)
    pinecone_db = PineconeVectorStore(index=index, embedding=embedding)
    
    ids = make_ids(chunks)
    pinecone_db.add_documents(chunks, ids=ids)
    
    expected_id = set(ids)
    stale_ids: list[str] = []
    for page in index.list():
        for vec_id in page:
            if vec_id not in expected_id:
                stale_ids.append(vec_id)
    
        
    if stale_ids:
       index.delete(ids=stale_ids)



def main() -> None:
    parser = argparse.ArgumentParser(description="Load the corpus into Pinecone.")
    parser.add_argument("--corpus", type=Path, required=True)
    args = parser.parse_args()
    load_dotenv()
    try:
        chunks = load_corpus(args.corpus)
    except ValueError as error:
        sys.exit(f"Ingest stopped: {error}")
    # An empty list would make store_chunks delete the whole index.
    if not chunks:
        sys.exit(f"Ingest stopped: no documents found in {args.corpus}")
    store_chunks(chunks, os.environ["PINECONE_INDEX_NAME"])
    print(f"Stored {len(chunks)} chunks.")


if __name__ == "__main__":
    main()

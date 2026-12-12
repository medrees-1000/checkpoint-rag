from pathlib import Path

from src.ingest import chunk_markdown, load_ticket


def test_intro_is_merged_into_first_section():
    """The intro shares a chunk with the first section, with title and doc_id."""
    md = (
        "# Sample Guide\n"
        "Intro line explaining the guide.\n"
        "## First Section\n"
        "First section body.\n"
        "## Second Section\n"
        "Second section body.\n"
    )
    doc_id = "product-docs/sample-guide.md"

    chunks = chunk_markdown(md, doc_id)

    assert len(chunks) == 2
    assert "# Sample Guide" in chunks[0].page_content
    assert "Intro line explaining the guide." in chunks[0].page_content
    assert "First section body." in chunks[0].page_content
    assert all(chunk.metadata.get("doc_id") == doc_id for chunk in chunks)


def test_intro_only_doc_is_not_lost():
    """A doc with no sections still produces one chunk."""
    chunks = chunk_markdown("# Standalone Title\nOnly intro text here.", "product-docs/intro-only.md")

    assert len(chunks) == 1
    assert "# Standalone Title" in chunks[0].page_content
    assert "Only intro text here." in chunks[0].page_content


def test_ticket_is_one_clean_chunk():
    doc_id = "tickets/ticket-1156-api-rate-limit-confusion.html"
    chunk = load_ticket(Path("corpus", doc_id).read_text(), doc_id)

    assert chunk.page_content.startswith("HX-1156: Hit 429 errors")
    assert "50ms sleep" in chunk.page_content
    assert "RESOLUTION" in chunk.page_content
    assert "font-family" not in chunk.page_content
    assert chunk.metadata == {"doc_id": doc_id}

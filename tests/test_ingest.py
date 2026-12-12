from pathlib import Path

import pytest

from src.ingest import chunk_markdown, load_corpus, load_runbook, load_ticket, make_ids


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


def test_every_document_is_loaded():
    chunks = load_corpus(Path("corpus"))

    assert len({chunk.metadata["doc_id"] for chunk in chunks}) == 100


def test_scan_without_matching_transcript_is_rejected(tmp_path):
    doc_id = "runbooks/customer-ops/vip-escalation.pdf"
    pdf = Path("corpus", doc_id)
    with pytest.raises(ValueError, match="has no text"):
        load_runbook(pdf, doc_id, tmp_path)

    stale = tmp_path / "runbooks/customer-ops/vip-escalation.md"
    stale.parent.mkdir(parents=True)
    stale.write_text("<!-- sha256: 0000 -->\n# Old text\n")
    with pytest.raises(ValueError, match="changed"):
        load_runbook(pdf, doc_id, tmp_path)


def test_ids_are_unique_and_repeatable():
    chunks = load_corpus(Path("corpus"))
    ids = make_ids(chunks)

    assert len(set(ids)) == len(chunks)
    assert ids == make_ids(load_corpus(Path("corpus")))
    assert ids[0] == f"{chunks[0].metadata['doc_id']}#0"


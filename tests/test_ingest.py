from src.ingest import chunk_markdown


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
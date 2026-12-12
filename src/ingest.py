from langchain_core.documents import Document
from langchain_text_splitters import MarkdownHeaderTextSplitter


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


import base64
import hashlib
from pathlib import Path

from dotenv import load_dotenv
from langchain.messages import HumanMessage
from langchain_openai import ChatOpenAI
from pypdf import PdfReader


def transcribe_page(pdf_path: Path) -> str:
    """Transcribe an image-only, one-page PDF with a vision model.

    Args:
        pdf_path: Path to a PDF holding one page with one image and no text.

    Returns:
        The page's text as Markdown, not yet reviewed.

    Raises:
        ValueError: If the PDF is not one page with exactly one image.
    """

    reader = PdfReader(pdf_path)
    if len(reader.pages) != 1:
        raise ValueError("Expected a single-page PDF.")
    page = reader.pages[0]
    if len(page.images) != 1:
        raise ValueError("Expected exactly one image on the page.")

    image = page.images[0]
    b64_image = base64.b64encode(image.data).decode("utf-8")
    
    prompt = f"""Transcribe the image into faithful Markdown following these rules:
       - Output only the transcribed text as Markdown (no introductory or concluding remarks).
       - Replace any illegible or uncertain words or characters with [illegible]; never guess or extrapolate.
       - Preserve original spelling, capitalization, punctuation, and line breaks without correcting or adding content.
    """

    mime_type = (
        "image/jpeg"
        if image.name.lower().endswith((".jpg", ".jpeg"))
        else "image/png"
    )
    message = HumanMessage(
        content=[
            {"type": "text", "text": prompt},
            {
                "type": "image_url",
                "image_url": {"url": f"data:{mime_type};base64,{b64_image}"},
            },
        ]
    )

    llm = ChatOpenAI(
        model='gpt-6-luna',
        max_retries=3)
    response = llm.invoke([message])

    return response.text


def save_transcripts(corpus: Path = Path("corpus"), out: Path = Path("transcripts")) -> None:
    """Transcribe every image-only PDF that has no transcript yet.

    Existing files are never overwritten, so reviewed text stays as reviewed.
    The first line of each file records the hash of the PDF it came from.
    """
    for pdf in sorted(corpus.glob("runbooks/*/*.pdf")):
        target = out / pdf.relative_to(corpus).with_suffix(".md")
        if target.exists() or any(page.extract_text().strip() for page in PdfReader(pdf).pages):
            continue
        digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
        text = transcribe_page(pdf)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"<!-- sha256: {digest} -->\n{text.strip()}\n")
        print("REVIEW:", target)


if __name__ == "__main__":
    load_dotenv()
    save_transcripts()

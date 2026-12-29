from io import BytesIO

from pypdf import PdfReader


def read_pages(data: bytes) -> list[str]:
    """Return the text of each page. Raises ValueError if the file can't be used."""
    try:
        reader = PdfReader(BytesIO(data))
        pages = [page.extract_text().replace("\x00", "") for page in reader.pages]
    except Exception as error:
        raise ValueError("That file isn't a PDF we can read.") from error
    if not any(text.strip() for text in pages):
        raise ValueError("No text found. Scanned PDFs aren't supported yet.")
    return pages
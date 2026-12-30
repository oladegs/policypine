from app.embeddings import embed_passages
from app.models import Document, Passage

MAX_CHARACTERS = 500
OVERLAP_LINES = 2


def split_page(text: str) -> list[str]:
    """Split a page into short passages. Each one repeats the last lines of the one before,
    so a sentence that falls on the edge isn't cut off from its meaning."""
    passages, current = [], []
    for line in filter(None, (line.strip() for line in text.splitlines())):
        if current and len(" ".join([*current, line])) > MAX_CHARACTERS:
            passages.append("\n".join(current))
            current = current[-OVERLAP_LINES:]
        current.append(line)
    if current:
        passages.append("\n".join(current))
    return passages


def add_passages(document: Document) -> None:
    """Split every page of a document and store an embedding for each passage."""
    pieces = [(page, text) for page in document.pages for text in split_page(page.text)]
    # Include the title, so "How many days?" in the Vacation Policy is clearly about vacation.
    vectors = embed_passages([f"{document.title}\n{text}" for _, text in pieces])
    for (page, text), vector in zip(pieces, vectors):
        page.passages.append(Passage(text=text, embedding=vector))
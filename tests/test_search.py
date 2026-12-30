import pytest

from app import passages, search
from app.database import SessionLocal
from app.embeddings import DIMENSIONS
from app.models import Document, Role
from app.passages import MAX_CHARACTERS, add_passages, split_page

TOPICS = ["salary", "vacation", "laptop"]


def fake_embedding(text: str) -> list[float]:
    """Stands in for the real model: one number per topic, so tests are fast and offline."""
    vector = [0.01] * DIMENSIONS
    for position, topic in enumerate(TOPICS):
        vector[position] += text.lower().count(topic)
    return vector


@pytest.fixture(autouse=True)
def fake_model(monkeypatch):
    monkeypatch.setattr(
        passages, "embed_passages", lambda texts: [fake_embedding(t) for t in texts]
    )
    monkeypatch.setattr(search, "embed_question", fake_embedding)


def test_search_never_returns_restricted_passages(document_id):
    with SessionLocal() as db:
        add_passages(db.get(Document, document_id))
        db.commit()
        assert search.search(db, Role.employee, "salary") == []
        found = search.search(db, Role.manager, "salary")
        assert [(match.title, match.page) for match in found] == [("Salary Bands", 1)]


def test_long_pages_are_split_with_overlap():
    lines = [f"Line {number} " + "x" * 90 for number in range(12)]
    pieces = split_page("\n".join(lines))
    assert len(pieces) > 1
    assert all(len(piece) <= MAX_CHARACTERS for piece in pieces)
    assert pieces[0].splitlines()[-2:] == pieces[1].splitlines()[:2]
    assert all(any(line in piece for piece in pieces) for line in lines)
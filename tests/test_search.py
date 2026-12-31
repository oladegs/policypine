import pytest

from app import search
from app.database import SessionLocal
from app.models import Document, Page, Role
from app.passages import MAX_CHARACTERS, add_passages, split_page


def test_search_never_returns_restricted_passages(document_id):
    with SessionLocal() as db:
        add_passages(db.get(Document, document_id))
        db.commit()
        assert search.search(db, Role.employee, "salary") == []
        found = search.search(db, Role.manager, "salary")
        assert [(match.title, match.page) for match in found] == [("Salary Bands", 1)]


def test_exact_words_are_found_when_meaning_misses(document_id, monkeypatch):
    with SessionLocal() as db:
        document = db.get(Document, document_id)
        document.pages[0].text = "We do not pay for parking tickets."
        document.pages += [
            Page(number=number, text="Salary and vacation.") for number in range(2, 32)
        ]
        add_passages(document)
        db.commit()
        # Pretend the meaning search misunderstands the question completely.
        wrong = search.embed_question("salary vacation")
        monkeypatch.setattr(search, "embed_question", lambda question: wrong)
        found = search.search(db, Role.manager, "Will you cover my parking ticket?")
        assert 1 in [match.page for match in found]


@pytest.mark.parametrize("question", ["the", "???", "a & b | (c", "it's 50% off!"])
def test_odd_questions_do_not_crash(document_id, question):
    with SessionLocal() as db:
        add_passages(db.get(Document, document_id))
        db.commit()
        assert search.search(db, Role.manager, question)


def test_long_pages_are_split_with_overlap():
    lines = [f"Line {number} " + "x" * 90 for number in range(12)]
    pieces = split_page("\n".join(lines))
    assert len(pieces) > 1
    assert all(len(piece) <= MAX_CHARACTERS for piece in pieces)
    assert pieces[0].splitlines()[-2:] == pieces[1].splitlines()[:2]
    assert all(any(line in piece for piece in pieces) for line in lines)

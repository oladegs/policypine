from collections import Counter
from dataclasses import dataclass

from sqlalchemy import Text, cast, func, select
from sqlalchemy.dialects.postgresql import TSQUERY
from sqlalchemy.orm import Session

from app.embeddings import embed_question
from app.models import Document, Page, Passage, Role
from app.permissions import visible_levels

CANDIDATES = 20  # how many passages each kind of search puts forward


@dataclass
class Match:
    document_id: int
    title: str
    page: int
    text: str
    distance: float  # 0 means the same meaning; bigger means less related


def search(db: Session, role: Role, question: str, limit: int = 5) -> list[Match]:
    """Search by meaning and by exact words, then combine the two rankings."""
    distance = Passage.embedding.cosine_distance(embed_question(question))
    allowed = (
        select(
            Passage.id, Document.id, Document.title, Page.number, Passage.text, distance
        )
        .select_from(Passage)
        .join(Passage.page)
        .join(Page.document)
        .where(Document.minimum_role.in_(visible_levels(role)))
        .order_by(distance)
    )
    by_meaning = [tuple(row) for row in db.execute(allowed.limit(CANDIDATES))]
    by_words = search_words(db, allowed, question)

    # Reciprocal rank fusion: a passage scores points for being near the top of a list,
    # and more if it appears in both.
    scores, matches = Counter(), {}
    for ranking in (by_meaning, by_words):
        for position, (passage_id, *details) in enumerate(ranking, start=1):
            scores[passage_id] += 1 / (60 + position)
            matches[passage_id] = Match(*details)
    return [matches[passage_id] for passage_id, _ in scores.most_common(limit)]


def search_words(db: Session, allowed, question: str) -> list[tuple]:
    """Find passages that share words with the question. Rare words count for more, so
    "parking" beats "company". PostgreSQL also matches endings: ticket finds tickets."""
    passage_words = func.to_tsvector("english", Document.title + " " + Passage.text)
    all_words = cast(func.plainto_tsquery("english", question), Text)
    any_word = cast(func.replace(all_words, "&", "|"), TSQUERY)
    asked = set(
        db.scalar(select(func.tsvector_to_array(func.to_tsvector("english", question))))
    )
    rows = db.execute(
        allowed.add_columns(func.tsvector_to_array(passage_words)).where(
            passage_words.op("@@")(any_word)
        )
    ).all()

    shared = [asked.intersection(row[-1]) for row in rows]
    found_in = Counter(word for words in shared for word in words)
    scored = [
        (sum(1 / found_in[word] for word in words), tuple(row[:-1]))
        for words, row in zip(shared, rows)
    ]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [row for _, row in scored[:CANDIDATES]]

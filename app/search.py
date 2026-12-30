from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.embeddings import embed_question
from app.models import Document, Page, Passage, Role
from app.permissions import visible_levels


@dataclass
class Match:
    document_id: int
    title: str
    page: int
    text: str
    distance: float  # 0 means the same meaning; bigger means less related


def search(db: Session, role: Role, question: str, limit: int = 5) -> list[Match]:
    distance = Passage.embedding.cosine_distance(embed_question(question))
    rows = db.execute(
        select(Document.id, Document.title, Page.number, Passage.text, distance)
        .select_from(Passage)
        .join(Passage.page)
        .join(Page.document)
        .where(Document.minimum_role.in_(visible_levels(role)))
        .order_by(distance)
        .limit(limit)
    )
    return [Match(*row) for row in rows]
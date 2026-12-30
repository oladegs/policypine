from sqlalchemy import select, text

from app.database import Base, SessionLocal, engine
from app.models import Document, Page
from app.passages import add_passages

with engine.begin() as connection:
    connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
Base.metadata.create_all(engine)
print("Tables ready:", ", ".join(Base.metadata.tables))

# Prepare any documents that were uploaded before search existed.
with SessionLocal() as db:
    for document in db.scalars(
        select(Document).where(~Document.pages.any(Page.passages.any()))
    ):
        add_passages(document)
        print("Prepared for search:", document.title)
    db.commit()
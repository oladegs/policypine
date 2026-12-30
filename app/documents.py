from fastapi import APIRouter, Depends, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import get_db, require_admin, require_user, templates
from app.models import Document, Page, Role, User
from app.pdf import read_pages
from app.permissions import visible_levels

from app.passages import add_passages
from app.search import search

MAX_BYTES = 10 * 1024 * 1024  # 10 MB

router = APIRouter()


def show_home(request: Request, user: User, db: Session, error: str | None = None):
    documents = db.scalars(
        select(Document)
        .where(Document.minimum_role.in_(visible_levels(user.role)))
        .order_by(Document.title)
    ).all()
    context = {"user": user, "documents": documents, "roles": list(Role), "error": error}
    return templates.TemplateResponse(
        request, "home.html", context, status_code=400 if error else 200
    )


@router.get("/")
def home(
    request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)
):
    return show_home(request, user, db)


@router.post("/documents")
def upload(
    request: Request,
    file: UploadFile,
    title: str = Form(),
    minimum_role: Role = Form(),
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        return show_home(request, user, db, "That file is larger than 10 MB.")
    try:
        texts = read_pages(data)
    except ValueError as error:
        return show_home(request, user, db, str(error))

    document = Document(title=title, minimum_role=minimum_role, uploaded_by=user.id)
    document.pages = [
        Page(number=number, text=text) for number, text in enumerate(texts, start=1)
    ]
    add_passages(document)
    db.add(document)
    db.commit()
    return RedirectResponse(f"/documents/{document.id}", status_code=303)


@router.get("/documents/{document_id}")
def show_document(
    document_id: int,
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.minimum_role.in_(visible_levels(user.role)),
        )
    )
    if document is None:
        # The same answer for "doesn't exist" and "not allowed", so nothing leaks.
        raise HTTPException(404, "Document not found.")
    return templates.TemplateResponse(request, "document.html", {"document": document})

@router.get("/search")
def search_page(
    request: Request,
    q: str = "",
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    matches = search(db, user.role, q) if q.strip() else []
    return templates.TemplateResponse(request, "search.html", {"q": q, "matches": matches})
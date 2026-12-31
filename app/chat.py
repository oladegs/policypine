from fastapi import APIRouter, Depends, Form, Request
from sqlalchemy.orm import Session

from app.answers import answer_question
from app.dependencies import get_db, require_user, templates
from app.llm import LLMError
from app.models import User

router = APIRouter()


@router.get("/ask")
def ask_page(request: Request, user: User = Depends(require_user)):
    return templates.TemplateResponse(request, "ask.html")


@router.post("/ask")
def ask(
    request: Request,
    question: str = Form(min_length=1, max_length=300),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    context = {"question": question}
    try:
        context["answer"] = answer_question(db, user.role, question)
    except LLMError as error:
        context["error"] = str(error)
    return templates.TemplateResponse(
        request, "ask.html", context, status_code=503 if "error" in context else 200
    )
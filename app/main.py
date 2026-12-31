from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from app import chat, documents
from app.config import settings
from app.dependencies import get_db, templates
from app.models import User
from app.security import check_password

app = FastAPI(title="PolicyPine")
app.add_middleware(SessionMiddleware, secret_key=settings.secret_key, same_site="lax")
app.include_router(documents.router)
app.include_router(chat.router)

@app.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html")


@app.post("/login")
def login(
    request: Request,
    email: str = Form(),
    password: str = Form(),
    db: Session = Depends(get_db),
):
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if not check_password(password, user.password_hash if user else None):
        return templates.TemplateResponse(
            request, "login.html", {"error": "Wrong email or password."}, status_code=401
        )
    request.session.clear()
    request.session["user_id"] = user.id
    return RedirectResponse("/", status_code=303)


@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)
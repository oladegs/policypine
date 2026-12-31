import json

import pytest

from app import answers
from app.database import SessionLocal
from app.llm import LLMError
from app.models import Document
from app.passages import add_passages


class FakeAI:
    """Replaces the real model: gives a set reply and remembers what it was sent."""

    def __init__(self):
        self.prompts = []
        self.reply = {"found": True, "answer": "B1 starts at $48,000.", "sources": [1]}

    def __call__(self, instructions, prompt, schema):
        self.prompts.append(prompt)
        if isinstance(self.reply, Exception):
            raise self.reply
        return json.dumps(self.reply)


@pytest.fixture
def fake_ai(monkeypatch, document_id):
    with SessionLocal() as db:
        add_passages(db.get(Document, document_id))
        db.commit()
    ai = FakeAI()
    monkeypatch.setattr(answers, "ask_llm", ai)
    return ai


def ask(client, question="What is the B1 salary?"):
    return client.post("/ask", data={"question": question})


def test_answer_links_to_its_page(fake_ai, login_as, document_id):
    page = ask(login_as("manager")).text
    assert "B1 starts at $48,000." in page
    assert f"/documents/{document_id}#page-1" in page


def test_restricted_text_never_reaches_the_ai(fake_ai, login_as):
    page = ask(login_as("employee")).text
    assert "couldn&#39;t find this" in page
    assert fake_ai.prompts == []


@pytest.mark.parametrize(
    "reply",
    [
        {"found": False, "answer": "", "sources": []},
        {"found": True, "answer": "Trust me.", "sources": []},
        {"found": True, "answer": "Trust me.", "sources": [99]},
    ],
)
def test_no_valid_source_means_no_answer(fake_ai, login_as, reply):
    fake_ai.reply = reply
    page = ask(login_as("manager")).text
    assert "couldn&#39;t find this" in page
    assert "Trust me." not in page


def test_ai_limit_shows_a_clear_message(fake_ai, login_as):
    fake_ai.reply = LLMError("The free AI limit was reached.")
    response = ask(login_as("manager"))
    assert response.status_code == 503
    assert "The free AI limit was reached." in response.text


def test_unreadable_reply_is_handled(fake_ai, login_as):
    fake_ai.reply = {"nonsense": True}
    assert ask(login_as("manager")).status_code == 503
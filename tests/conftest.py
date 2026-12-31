import os

# Set before importing the app, so tests never touch your real data.
os.environ["POSTGRES_DB"] = "policypine_test"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import Document, Page, Role, User
from app.security import hash_password
from app import passages, search
from app.embeddings import DIMENSIONS

PASSWORD = "test-password"


@pytest.fixture(scope="session", autouse=True)
def test_database():
    server = create_engine(
        settings.database_url.set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    with server.connect() as connection:
        connection.execute(text("DROP DATABASE IF EXISTS policypine_test WITH (FORCE)"))
        connection.execute(text("CREATE DATABASE policypine_test"))
    server.dispose()
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION vector"))

@pytest.fixture
def document_id():
    """Start with empty tables, one user per role and one manager-only document."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        users = {
            role: User(
                email=f"{role.value}@example.com",
                password_hash=hash_password(PASSWORD),
                role=role,
            )
            for role in Role
        }
        db.add_all(users.values())
        db.flush()
        document = Document(
            title="Salary Bands",
            minimum_role=Role.manager,
            uploaded_by=users[Role.admin].id,
            pages=[Page(number=1, text="Band B1 starts at $48,000.")],
        )
        db.add(document)
        db.commit()
        return document.id


@pytest.fixture
def login_as():
    def login(role: str) -> TestClient:
        client = TestClient(app)
        response = client.post(
            "/login", data={"email": f"{role}@example.com", "password": PASSWORD}
        )
        assert response.status_code == 200
        return client

    return login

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



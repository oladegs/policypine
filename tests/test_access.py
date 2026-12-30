import pytest
from fastapi.testclient import TestClient

from app.main import app


def test_employee_cannot_see_manager_document(document_id, login_as):
    employee = login_as("employee")

    assert "Salary Bands" not in employee.get("/").text

    response = employee.get(f"/documents/{document_id}")
    assert response.status_code == 404
    assert "$48,000" not in response.text


@pytest.mark.parametrize("role", ["manager", "admin"])
def test_higher_roles_can_see_it(document_id, login_as, role):
    response = login_as(role).get(f"/documents/{document_id}")
    assert response.status_code == 200
    assert "$48,000" in response.text


@pytest.mark.parametrize("role", ["employee", "manager"])
def test_only_admins_can_upload(document_id, login_as, role):
    response = login_as(role).post(
        "/documents",
        data={"title": "Fake", "minimum_role": "employee"},
        files={"file": ("fake.pdf", b"fake", "application/pdf")},
    )
    assert response.status_code == 403


def test_visitors_are_sent_to_login(document_id):
    response = TestClient(app).get(f"/documents/{document_id}", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_wrong_password_is_rejected(document_id):
    response = TestClient(app).post(
        "/login", data={"email": "admin@example.com", "password": "wrong"}
    )
    assert response.status_code == 401
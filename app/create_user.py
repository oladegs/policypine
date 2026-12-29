from getpass import getpass

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Role, User
from app.security import hash_password

email = input("Email: ").strip().lower()
role = input("Role (employee, manager or admin): ").strip().lower()
password = getpass("Password (hidden as you type): ")

if role not in [r.value for r in Role]:
    raise SystemExit("That role doesn't exist.")
if len(password) < 8:
    raise SystemExit("Use at least 8 characters.")

with SessionLocal() as db:
    if db.scalar(select(User).where(User.email == email)):
        raise SystemExit("That email already has an account.")
    db.add(User(email=email, password_hash=hash_password(password), role=Role(role)))
    db.commit()

print(f"Created {role}: {email}")
from pwdlib import PasswordHash

password_hasher = PasswordHash.recommended()
DUMMY_HASH = password_hasher.hash("not-a-real-password")


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def check_password(password: str, saved_hash: str | None) -> bool:
    # With no user, check a dummy hash anyway, so the reply takes just as long and nobody can tell which emails have accounts.
    matches = password_hasher.verify(password, saved_hash or DUMMY_HASH)
    return matches and saved_hash is not None
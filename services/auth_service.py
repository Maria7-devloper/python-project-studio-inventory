"""Admin account: only a salted password hash is stored, never the password."""
import json
import os
import secrets
from pathlib import Path
from werkzeug.security import check_password_hash, generate_password_hash


def create_admin(path, username, password):
    username = username.strip()
    if not username or len(password) < 8:
        raise ValueError("Username is required and password needs at least 8 characters")
    data = {"username": username, "password_hash": generate_password_hash(password)}
    Path(path).write_text(json.dumps(data), encoding="utf-8")


def admin_exists(path):
    return Path(path).exists()


def verify(path, username, password):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return (username.strip() == data["username"]
                and check_password_hash(data["password_hash"], password))
    except (OSError, ValueError, KeyError):
        return False


def secret_key(path):
    """Random session key, created once and kept out of Git."""
    path = Path(path)
    if not path.exists() or not path.read_text().strip():
        path.write_text(secrets.token_hex(32))
        os.chmod(path, 0o600)
    return path.read_text().strip()

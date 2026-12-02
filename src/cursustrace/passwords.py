"""Generate job-site account passwords."""

from __future__ import annotations

import secrets
import string

PASSWORD_LENGTH = 16
SPECIAL_CHARACTERS = "!@#$%^&*_-+="
_ALPHABET = string.ascii_letters + string.digits + SPECIAL_CHARACTERS


def generate_password(length: int = PASSWORD_LENGTH) -> str:
    """Return a random password with upper/lowercase letters, a digit, and a symbol."""
    if length < 4:
        raise ValueError("Password length must be at least 4.")
    required = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
        secrets.choice(SPECIAL_CHARACTERS),
    ]
    characters = required + [secrets.choice(_ALPHABET) for _ in range(length - len(required))]
    secrets.SystemRandom().shuffle(characters)
    return "".join(characters)

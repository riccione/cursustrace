"""Tests for generated job-site account passwords."""

from __future__ import annotations

import re

import pytest

from cursustrace.passwords import PASSWORD_LENGTH, SPECIAL_CHARACTERS, generate_password


def test_generated_password_meets_requirements() -> None:
    password = generate_password()

    assert len(password) == PASSWORD_LENGTH
    assert re.search(r"[A-Z]", password)
    assert re.search(r"[a-z]", password)
    assert re.search(r"\d", password)
    assert any(character in SPECIAL_CHARACTERS for character in password)


def test_generated_passwords_differ() -> None:
    assert len({generate_password() for _ in range(10)}) == 10


def test_generate_password_rejects_short_lengths() -> None:
    with pytest.raises(ValueError, match="at least 4"):
        generate_password(3)

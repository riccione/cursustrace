"""Tests for phone number display formatting."""

from __future__ import annotations

import pytest

from cursustrace.phones import format_phone


@pytest.mark.parametrize(
    ("raw", "formatted"),
    (
        ("+381665124556", "+381 66 512 4556"),
        ("+381 66 512 4556", "+381 66 512 4556"),
        ("+381641234567", "+381 64 123 4567"),
        ("+381111234567", "+381 11 123 4567"),
        ("+14155552671", "+1 415-555-2671"),
        ("+442079460958", "+44 20 7946 0958"),
    ),
)
def test_format_phone_spaces_international_numbers(raw: str, formatted: str) -> None:
    assert format_phone(raw) == formatted


def test_format_phone_leaves_non_international_values_unchanged() -> None:
    assert format_phone("555-0100") == "555-0100"
    assert format_phone("0665124556") == "0665124556"
    assert format_phone("+381") == "+381"


def test_format_phone_handles_blank_values() -> None:
    assert format_phone("") == ""
    assert format_phone("   ") == ""

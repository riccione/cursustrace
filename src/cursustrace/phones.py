"""Phone number display formatting."""

from __future__ import annotations

import phonenumbers

_SERBIAN_COUNTRY_CODE = 381
_SERBIAN_NATIONAL_DIGITS = 9


def format_phone(value: str) -> str:
    """Return an international phone number spaced for display, else the trimmed input."""
    text = (value or "").strip()
    if not text:
        return ""
    try:
        number = phonenumbers.parse(text, None)
    except phonenumbers.NumberParseException:
        return text
    if not phonenumbers.is_valid_number(number):
        return text

    national = str(number.national_number)
    if number.country_code == _SERBIAN_COUNTRY_CODE and len(national) == _SERBIAN_NATIONAL_DIGITS:
        return f"+{number.country_code} {national[:2]} {national[2:5]} {national[5:]}"
    return phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.INTERNATIONAL)

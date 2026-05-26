import re

import phonenumbers


def normalize_phone(raw: str, default_region: str = "US") -> str | None:
    """Return E.164 phone (+...) or None if invalid."""
    text = raw.strip()
    if not text:
        return None

    if text.startswith("+"):
        try:
            parsed = phonenumbers.parse(text, None)
        except phonenumbers.NumberParseException:
            return None
    else:
        digits = re.sub(r"\D", "", text)
        if not digits:
            return None
        try:
            parsed = phonenumbers.parse("+" + digits, None)
        except phonenumbers.NumberParseException:
            try:
                parsed = phonenumbers.parse(digits, default_region)
            except phonenumbers.NumberParseException:
                return None

    if not phonenumbers.is_valid_number(parsed):
        return None

    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)


def parse_phone_list(text: str, default_region: str = "US") -> tuple[list[str], list[str]]:
    """Split input into valid E.164 numbers and invalid lines."""
    valid: list[str] = []
    invalid: list[str] = []
    seen: set[str] = set()

    for line in text.splitlines():
        raw = line.strip()
        if not raw or raw.startswith("#"):
            continue
        phone = normalize_phone(raw, default_region)
        if phone is None:
            invalid.append(raw)
        elif phone not in seen:
            seen.add(phone)
            valid.append(phone)

    return valid, invalid


def api_phone(phone_e164: str) -> str:
    """Telegram importContacts expects digits with country code, no '+'."""
    return phone_e164.lstrip("+")

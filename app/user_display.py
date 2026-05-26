"""Format Telegram user fields for the results list."""

from telethon.tl.types import User


def display_name(user: User | None, phone: str = "") -> str:
    if user is None:
        return phone or "Unknown"
    parts = [user.first_name or "", user.last_name or ""]
    name = " ".join(p for p in parts if p).strip()
    if name:
        return name
    if user.username:
        return user.username
    return phone or "Unknown"


def format_username(user: User | None) -> str:
    if user and user.username:
        return f"@{user.username}"
    return ""


def initials(text: str) -> str:
    text = text.strip()
    if not text:
        return "?"
    if text.startswith("+"):
        return text[-2:].upper() if len(text) >= 2 else "?"
    parts = text.replace("@", "").split()
    if len(parts) >= 2:
        return (parts[0][:1] + parts[1][:1]).upper()
    return text[:2].upper()


AVATAR_COLORS = (
    "#5599ff",
    "#e17076",
    "#7bc862",
    "#e5ca77",
    "#50a2e9",
    "#9c84ef",
    "#f5a623",
    "#4fae4e",
)


def avatar_color(seed: str) -> str:
    return AVATAR_COLORS[hash(seed) % len(AVATAR_COLORS)]

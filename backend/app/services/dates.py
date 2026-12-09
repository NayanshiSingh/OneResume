"""Profile dates: experience dates are stored as text, "YYYY-MM" or "Present"."""

import re
from datetime import date

_MONTH = re.compile(r"^\s*(\d{4})(?:-(\d{1,2}))?\s*$")
_ONGOING = {"present", "current", "now"}


def is_ongoing(text: str | None) -> bool:
    return bool(text) and text.strip().lower() in _ONGOING


def parse_month(text: str | None, today: date | None = None) -> date | None:
    """First day of the month a date names; ongoing words mean this month. None when unreadable."""
    if not text:
        return None
    if is_ongoing(text):
        today = today or date.today()
        return date(today.year, today.month, 1)
    match = _MONTH.match(text)
    if not match:
        return None
    month = int(match.group(2) or 1)
    return date(int(match.group(1)), month, 1) if 1 <= month <= 12 else None


_MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def display_month(text: str | None) -> str:
    """How a resume shows a stored date: "2023-01" → "Jan 2023", "2023" stays "2023".

    Ongoing words become "Present"; anything unreadable is shown exactly as the user wrote it.
    """
    if not text:
        return ""
    if is_ongoing(text):
        return "Present"
    match = _MONTH.match(text)
    if not match or (match.group(2) and not 1 <= int(match.group(2)) <= 12):
        return text.strip()
    return f"{_MONTH_NAMES[int(match.group(2)) - 1]} {match.group(1)}" if match.group(2) else match.group(1)


def date_range(start: str | None, end: str | None) -> str:
    """ "Jan 2023 – Present"; a missing end means the role is ongoing."""
    return " – ".join(p for p in [display_month(start), display_month(end) or "Present"] if p)


def months_between(start: date, end: date) -> int:
    """Whole months from start to end, counting both months: 2024-01 to 2024-03 is 3."""
    return (end.year - start.year) * 12 + end.month - start.month + 1

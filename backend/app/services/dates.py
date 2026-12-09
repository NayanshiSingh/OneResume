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


def months_between(start: date, end: date) -> int:
    """Whole months from start to end, counting both months: 2024-01 to 2024-03 is 3."""
    return (end.year - start.year) * 12 + end.month - start.month + 1

"""Years-of-experience requirements: how many years asked for, and how many the profile shows.

Only experience entries are counted, overlapping months are counted once, and
entries with dates that can't be read are listed rather than guessed.
"""

import re
from dataclasses import dataclass, field
from datetime import date

from app.services.dates import months_between, parse_month

# "3+ years", "2-4 years", "1 to 3 yrs", "over 5 years": the first number is the minimum.
_YEARS = re.compile(r"(\d+(?:\.\d+)?)\s*(?:\+|(?:-|–|to)\s*\d+(?:\.\d+)?)?\s*\+?\s*(?:years?|yrs?)\b", re.IGNORECASE)


@dataclass
class Period:
    id: str
    title: str
    start: str | None
    end: str | None


@dataclass
class YearsCount:
    required: float
    total_months: int = 0
    counted: list[dict] = field(default_factory=list)  # {"id", "title", "months"}
    unreadable: list[dict] = field(default_factory=list)  # {"id", "title"}
    matched_on: list[str] = field(default_factory=list)  # words an entry had to mention to be counted

    @property
    def meets(self) -> bool:
        return self.total_months >= self.required * 12

    def to_dict(self) -> dict:
        return {"required": self.required, "total_months": self.total_months, "counted": self.counted,
                "unreadable": self.unreadable, "matched_on": self.matched_on}


def required_years(requirement: str) -> float | None:
    match = _YEARS.search(requirement)
    return float(match.group(1)) if match else None


def without_years(requirement: str) -> str:
    """The requirement with its years phrase removed, e.g. '2+ years of Python' → ' of Python'."""
    return _YEARS.sub(" ", requirement)


def count(required: float, periods: list[Period], matched_on: list[str], today: date | None = None) -> YearsCount:
    result = YearsCount(required=required, matched_on=matched_on)
    spans: list[tuple[date, date]] = []
    for period in periods:
        start, end = parse_month(period.start, today), parse_month(period.end or "Present", today)
        if start is None or end is None or end < start:
            result.unreadable.append({"id": period.id, "title": period.title})
            continue
        spans.append((start, end))
        result.counted.append({"id": period.id, "title": period.title, "months": months_between(start, end)})

    merged: list[list[date]] = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    result.total_months = sum(months_between(start, end) for start, end in merged)
    return result

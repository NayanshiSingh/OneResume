from datetime import date

import pytest

from app.services.dates import months_between, parse_month


@pytest.mark.parametrize("text, expected", [
    ("2024-03", date(2024, 3, 1)),
    ("2024-3", date(2024, 3, 1)),
    ("2024", date(2024, 1, 1)),
    (" Present ", date(2026, 12, 1)),
    ("current", date(2026, 12, 1)),
    ("2024-13", None),
    ("March 2024", None),
    ("", None),
    (None, None),
])
def test_parse_month(text, expected):
    assert parse_month(text, today=date(2026, 12, 9)) == expected


def test_months_between_counts_both_ends():
    assert months_between(date(2024, 1, 1), date(2024, 3, 1)) == 3
    assert months_between(date(2023, 11, 1), date(2024, 2, 1)) == 4
    assert months_between(date(2024, 5, 1), date(2024, 5, 1)) == 1

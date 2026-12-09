"""Years-of-experience requirements are counted from experience dates, never guessed."""

from datetime import date
from types import SimpleNamespace as NS

import pytest

from app.domain.resume_draft import JDData
from app.services.evidence_service import NEEDS_CONFIRMATION, NOT_FOUND, coverage
from app.services.experience_years import Period, count, required_years

TODAY = date(2026, 12, 9)


@pytest.mark.parametrize("text, expected", [
    ("3+ years of Python", 3.0),
    ("2-4 years professional backend development experience", 2.0),
    ("1 to 3 yrs QA automation", 1.0),
    ("1+ year Java development experience", 1.0),
    ("Over 5 years in industry", 5.0),
    ("0-2 years .NET development", 0.0),
    ("Python or Java", None),
    ("Graduating in 2027", None),
])
def test_required_years(text, expected):
    assert required_years(text) == expected


def test_overlapping_jobs_are_counted_once():
    result = count(2, [
        Period("a", "Engineer at Acme", "2023-01", "2024-06"),   # 18 months
        Period("b", "Contractor at Beta", "2024-01", "2024-12"),  # 12 months, 6 overlap
    ], [], TODAY)
    assert [c["months"] for c in result.counted] == [18, 12]
    assert result.total_months == 24
    assert result.meets


def test_present_counts_up_to_this_month_and_bad_dates_are_listed():
    result = count(1, [
        Period("a", "Engineer at Acme", "2026-01", "Present"),
        Period("b", "Intern at Beta", "Summer 2023", "2023-08"),
        Period("c", "Intern at Gamma", "2024-06", "2024-01"),
    ], [], TODAY)
    assert result.total_months == 12
    assert [u["id"] for u in result.unreadable] == ["b", "c"]


def _profile(*jobs):
    return NS(
        experience=[NS(id=f"exp{i}", role=role, company=company, start_date=start, end_date=end,
                       bullets=[NS(id=f"exp{i}.b0", bullet_text=text)])
                    for i, (role, company, start, end, text) in enumerate(jobs)],
        projects=[], education=[], certifications=[], achievements=[], skills=[],
    )


CAREER_CHANGER = _profile(
    ("Operations Manager", "Freightco", "2016-01", "2022-12", "Ran warehouse scheduling for 40 staff"),
    ("Junior Software Engineer", "Tidewell", "2025-06", "Present", "Built React and Node.js features"),
)


def test_only_entries_about_the_requirement_are_counted():
    [match] = coverage(CAREER_CHANGER, JDData(must_have_skills=["2-5 years professional software engineering experience"]))
    assert match.label == NOT_FOUND
    assert [e.id for e in match.evidence] == ["exp1"]
    assert match.years.matched_on == ["engineering", "software"]
    assert match.years.required == 2.0 and match.years.total_months < 24


def test_enough_years_still_needs_confirmation():
    [match] = coverage(CAREER_CHANGER, JDData(must_have_skills=["3+ years of experience"]))
    # No topic words, so every job counts; word matching can't say it is the right kind of work.
    assert match.label == NEEDS_CONFIRMATION
    assert {c["id"] for c in match.years.counted} == {"exp0", "exp1"}
    assert match.to_dict()["years"]["total_months"] == match.years.total_months


def test_zero_years_is_for_the_user_to_confirm():
    [match] = coverage(_profile(), JDData(must_have_skills=["0-2 years .NET development"]))
    assert match.label == NEEDS_CONFIRMATION and match.evidence == []


def test_topic_words_share_stems_but_short_names_stay_exact():
    profile = _profile(
        ("Backend Engineer", "Acme", "2020-01", "2023-12", "Built Python services"),
        ("Frontend Developer", "Beta", "2024-01", "Present", "Built JavaScript dashboards"),
    )
    [engineering, java] = coverage(profile, JDData(must_have_skills=["3+ years engineering experience", "2+ years Java"]))
    assert [e.id for e in engineering.evidence] == ["exp0"]
    assert java.evidence == [] and java.label == NOT_FOUND

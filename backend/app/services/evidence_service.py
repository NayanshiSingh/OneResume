"""Evidence matching: which profile entries support each job requirement.

Labels:
  supported           an experience, project, education, certification, or
                      achievement entry mentions the requirement
  needs_confirmation  only the skills list mentions it, or every entry that
                      mentions it only describes helping ("helped with X")
  not_found           nothing in the profile mentions it

Matching is token-based, so "Java" never matches "JavaScript", "C" never
matches "C#", and the skill "R" never matches "React".

Years-of-experience requirements ("2+ years of backend development") are
counted from experience dates instead. Word matching cannot tell whether a
job is the right kind of experience, so enough years is at most
needs_confirmation, and the counted entries are shown for the user to judge.

A not_found requirement lists related evidence that was considered (entries
sharing a meaningful word) so the user can see why it did not count.
"""

import re
from dataclasses import dataclass, field

from app.domain.resume_draft import JDData
from app.services import experience_years
from app.services.experience_years import YearsCount

SUPPORTED = "supported"
NEEDS_CONFIRMATION = "needs_confirmation"
NOT_FOUND = "not_found"
_RANK = {NOT_FOUND: 0, NEEDS_CONFIRMATION: 1, SUPPORTED: 2}

_TOKEN = re.compile(r"\.?[a-z0-9][a-z0-9.+#-]*")
_ALIASES = {
    "js": "javascript", "ts": "typescript", "node": "node.js", "nodejs": "node.js",
    "reactjs": "react", "react.js": "react", "postgres": "postgresql", "k8s": "kubernetes",
    "golang": "go", "py": "python", "nextjs": "next.js", "vuejs": "vue", "vue.js": "vue",
    "endpoint": "api",
}
# Bullets that only describe helping are evidence of exposure, not of the skill itself:
# "Helped the team with the Kubernetes deployment". Helping other people with a skill
# ("Help students debug JavaScript") still shows the skill, so only these phrasings count.
_HEDGED = re.compile(
    r"\b(?:help(?:ed|ing)?|assist(?:ed|ing)?|support(?:ed|ing)?)\s+(?:the\s+team\s+)?(?:with|in|on)\b"
    r"|\bhelped\s+the\s+team\b|\bparticipated\s+in\b|\binvolved\s+in\b|\bexposure\s+to\b|\bshadowed\b",
    re.IGNORECASE,
)
_ALTERNATIVES = re.compile(r"\s*,\s*(?:or\s+)?|\s+or\s+", re.IGNORECASE)
# Words that say nothing about what kind of experience is meant.
_GENERIC = {
    "a", "an", "and", "the", "of", "in", "on", "with", "for", "to", "or", "as", "at", "by", "such", "similar",
    "experience", "experienced", "professional", "commercial", "industry", "relevant", "proven", "solid", "strong",
    "working", "work", "knowledge", "hands-on", "including", "plus", "least", "minimum", "over", "year", "years",
    "yrs", "count", "counts", "equivalent", "related", "field", "skill", "ability", "understanding", "familiarity",
    "development", "developing", "building", "production", "environment", "internship", "project", "practical",
}
MAX_RELATED = 2


def _canonical(token: str) -> str:
    token = token.rstrip(".-")
    token = _ALIASES.get(token, token)
    # Treat simple plurals alike on both sides: "APIs" matches "API".
    if len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
        token = _ALIASES.get(token[:-1], token[:-1])
    return token


def tokens(text: str) -> list[str]:
    return [_canonical(t) for t in _TOKEN.findall(text.lower()) if t.rstrip(".-")]


def contains_term(text_tokens: list[str], term: str) -> bool:
    term_tokens = tokens(term)
    if not term_tokens:
        return False
    n = len(term_tokens)
    return any(text_tokens[i:i + n] == term_tokens for i in range(len(text_tokens) - n + 1))


@dataclass
class Evidence:
    id: str
    kind: str  # bullet | experience | project | education | certification | achievement | skill
    text: str
    _tokens: list[str] = field(default_factory=list, repr=False)

    def __post_init__(self):
        self._tokens = tokens(self.text)


def _evidence_dicts(items: list[Evidence]) -> list[dict]:
    return [{"id": e.id, "kind": e.kind, "text": e.text} for e in items]


@dataclass
class RequirementMatch:
    requirement: str
    importance: str  # required | preferred
    label: str
    evidence: list[Evidence] = field(default_factory=list)
    related: list[Evidence] = field(default_factory=list)  # considered for a not_found requirement
    years: YearsCount | None = None

    def to_dict(self) -> dict:
        return {
            "requirement": self.requirement,
            "importance": self.importance,
            "label": self.label,
            "evidence": _evidence_dicts(self.evidence),
            "related": _evidence_dicts(self.related),
            "years": self.years.to_dict() if self.years else None,
        }


def collect_evidence(profile) -> list[Evidence]:
    evidence = []
    for exp in profile.experience:
        evidence.append(Evidence(exp.id, "experience", f"{exp.role} at {exp.company}"))
        evidence += [Evidence(b.id, "bullet", b.bullet_text) for b in exp.bullets]
    for proj in profile.projects:
        parts = [proj.project_title, proj.description or "", proj.tech_stack or ""]
        evidence.append(Evidence(proj.id, "project", " | ".join(p for p in parts if p)))
        evidence += [Evidence(b.id, "bullet", b.bullet_text) for b in proj.bullets]
    for edu in profile.education:
        evidence.append(Evidence(edu.id, "education", " ".join(p for p in [edu.degree, edu.field_of_study or ""] if p)))
    for cert in profile.certifications:
        evidence.append(Evidence(cert.id, "certification", " ".join(p for p in [cert.name, cert.issuing_organization or ""] if p)))
    for ach in profile.achievements:
        evidence.append(Evidence(ach.id, "achievement", " ".join(p for p in [ach.title, ach.description or ""] if p)))
    evidence += [Evidence(s.id, "skill", s.skill_name) for s in profile.skills]
    return evidence


def alternatives(requirement: str) -> list[str]:
    """'Python, Java, or C++' → ['Python', 'Java', 'C++']; 'CI/CD' stays whole."""
    return [part.strip() for part in _ALTERNATIVES.split(requirement) if part.strip()]


def match_requirement(requirement: str, importance: str, evidence: list[Evidence]) -> RequirementMatch:
    terms = alternatives(requirement)
    hits = [e for e in evidence if any(contains_term(e._tokens, term) for term in terms)]
    demonstrated = [e for e in hits if e.kind != "skill"]
    if any(not _HEDGED.search(e.text) for e in demonstrated):
        return RequirementMatch(requirement, importance, SUPPORTED, demonstrated)
    if demonstrated:
        return RequirementMatch(requirement, importance, NEEDS_CONFIRMATION, demonstrated)
    if hits:
        return RequirementMatch(requirement, importance, NEEDS_CONFIRMATION, hits)
    return RequirementMatch(requirement, importance, NOT_FOUND, [])


def meaningful_tokens(text: str) -> set[str]:
    return {t for t in tokens(text) if t not in _GENERIC and not t[0].isdigit()}


TOPIC_PREFIX_MIN = 5


def _mentions_topic(entry_tokens: list[str], word: str) -> bool:
    """Whole-word match, or a shared stem of 5+ letters: "engineer" counts for "engineering".

    Short words must match exactly so "Java" still never counts for "JavaScript".
    """
    return any(
        t == word or (min(len(t), len(word)) >= TOPIC_PREFIX_MIN and (t.startswith(word) or word.startswith(t)))
        for t in entry_tokens
    )


def match_years(requirement: str, importance: str, required: float, profile) -> RequirementMatch:
    """Count experience entries that mention what the requirement is about (all entries if it doesn't say)."""
    topic = sorted(meaningful_tokens(experience_years.without_years(requirement)))
    periods, entries = [], {}
    for exp in profile.experience:
        title = f"{exp.role} at {exp.company}"
        entry_tokens = tokens(" ".join([title, *(b.bullet_text for b in exp.bullets)]))
        if not topic or any(_mentions_topic(entry_tokens, word) for word in topic):
            periods.append(experience_years.Period(exp.id, title, exp.start_date, exp.end_date))
            entries[exp.id] = Evidence(exp.id, "experience", title)
    years = experience_years.count(required, periods, topic)
    counted = [entries[c["id"]] for c in years.counted]
    # "0-2 years" asks for nothing, so it is for the user to confirm even with no entries counted.
    label = NEEDS_CONFIRMATION if years.meets and (counted or required == 0) else NOT_FOUND
    return RequirementMatch(requirement, importance, label, counted, years=years)


def related_evidence(requirement: str, evidence: list[Evidence], limit: int = MAX_RELATED) -> list[Evidence]:
    """Entries sharing the most meaningful words with a requirement they don't satisfy."""
    wanted = meaningful_tokens(requirement)
    scored = [(len(wanted & set(e._tokens)), i, e) for i, e in enumerate(evidence) if e.kind != "skill"]
    ranked = sorted((s for s in scored if s[0] > 0), key=lambda s: (-s[0], s[1]))
    return [e for _, _, e in ranked[:limit]]


def _match(requirement: str, importance: str, evidence: list[Evidence], profile) -> RequirementMatch:
    required = experience_years.required_years(requirement)
    if required is not None:
        return match_years(requirement, importance, required, profile)
    match = match_requirement(requirement, importance, evidence)
    if match.label == NOT_FOUND:
        match.related = related_evidence(requirement, evidence)
    return match


def coverage(profile, jd: JDData) -> list[RequirementMatch]:
    evidence = collect_evidence(profile)
    required = [_match(r, "required", evidence, profile) for r in jd.must_have_skills]
    preferred = [_match(r, "preferred", evidence, profile) for r in jd.nice_to_have_skills]
    return required + preferred


def best_label(labels: list[str]) -> str:
    return max(labels, key=_RANK.__getitem__, default=NOT_FOUND)

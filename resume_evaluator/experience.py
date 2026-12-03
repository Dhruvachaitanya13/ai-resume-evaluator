"""Years-of-experience estimates for résumés and job descriptions."""

from __future__ import annotations

import re
from datetime import date

_MONTHS = {
    m: i
    for i, names in enumerate(
        [
            ("jan", "january"),
            ("feb", "february"),
            ("mar", "march"),
            ("apr", "april"),
            ("may",),
            ("jun", "june"),
            ("jul", "july"),
            ("aug", "august"),
            ("sep", "sept", "september"),
            ("oct", "october"),
            ("nov", "november"),
            ("dec", "december"),
        ],
        start=1,
    )
    for m in names
}
_MONTH = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?"
    r"|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
)


def _point_re(n: str) -> str:
    return (
        rf"(?:(?:(?P<{n}m>{_MONTH})\.?\s+)?(?P<{n}y>(?:19|20)\d{{2}})"
        rf"|(?P<{n}m2>\d{{1,2}})/(?P<{n}y2>(?:19|20)\d{{2}}))"
    )


_RANGE = re.compile(
    _point_re("a") + r"\s*(?:-|\u2013|\u2014|to)\s*(?:" + _point_re("b") + r"|(?P<present>present|current|now|today))",
    re.IGNORECASE,
)
_REQUIRED = re.compile(
    r"(?P<n>\d{1,2})\s*\+?\s*(?:-\s*\d{1,2}\s*)?(?:years?|yrs?)(?:\s+of)?(?:\s+\w+){0,4}?\s+(?:experience|exp\b)",
    re.IGNORECASE,
)

Month = int  # months since year 0


def _point(m: re.Match[str], prefix: str) -> Month | None:
    year = m.group(f"{prefix}y") or m.group(f"{prefix}y2")
    if not year:
        return None
    mon_name = m.group(f"{prefix}m")
    if mon_name:
        month = _MONTHS[mon_name.lower()[:3]]
    elif m.group(f"{prefix}m2"):
        month = max(1, min(12, int(m.group(f"{prefix}m2"))))
    else:
        month = 1
    return int(year) * 12 + month - 1


def employment_spans(text: str, today: date | None = None) -> list[tuple[Month, Month]]:
    today = today or date.today()
    now = today.year * 12 + today.month - 1
    spans = []
    for m in _RANGE.finditer(text):
        start = _point(m, "a")
        end = now if m.group("present") else _point(m, "b")
        if start is None or end is None or end < start or start > now:
            continue
        spans.append((start, min(end, now)))
    return spans


_SECTION = re.compile(r"^\s*([A-Za-z][A-Za-z &/]{2,40}?)\s*:?\s*$", re.MULTILINE)
_SKIP_SECTIONS = re.compile(r"^(education|academic|certifications?|courses?|coursework)\b", re.IGNORECASE)
_KNOWN_SECTIONS = re.compile(
    r"^(education|academic|experience|work experience|professional experience|employment|projects?|skills|"
    r"technical skills|certifications?|courses?|coursework|publications?|summary|profile|awards|leadership|"
    r"volunteering|activities|interests)\b",
    re.IGNORECASE,
)


def without_education(text: str) -> str:
    """Drop Education-like sections so degree dates don't count as work."""
    out, skipping = [], False
    for line in text.splitlines():
        m = _SECTION.match(line)
        if m and _KNOWN_SECTIONS.match(m.group(1)):
            skipping = bool(_SKIP_SECTIONS.match(m.group(1)))
            if skipping:
                continue
        if not skipping:
            out.append(line)
    return "\n".join(out)


def years_of_experience(text: str, today: date | None = None) -> float:
    """Years covered by dated roles, counting overlaps once and ignoring education."""
    spans = sorted(employment_spans(without_education(text), today))
    total, cur_start, cur_end = 0, None, None
    for start, end in spans:
        if cur_end is None or start > cur_end + 1:
            if cur_end is not None:
                total += cur_end - cur_start + 1
            cur_start, cur_end = start, end
        else:
            cur_end = max(cur_end, end)
    if cur_end is not None:
        total += cur_end - cur_start + 1
    return round(total / 12, 1)


def required_years(job_description: str) -> int | None:
    """Smallest 'N+ years of experience' requirement in a job description."""
    found = [int(m.group("n")) for m in _REQUIRED.finditer(job_description)]
    return min(found) if found else None

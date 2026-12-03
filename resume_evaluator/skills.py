"""Skill extraction against a curated taxonomy.

Matching is deterministic: every alias is compiled to a regex with custom word
boundaries so that names such as ``C++``, ``C#`` and ``Node.js`` match while
substrings (``java`` inside ``javascript``) do not.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources

# A skill boundary is anything that is not a letter, digit, '+', '#' or '.'
# followed by a word character. This keeps "c++" and "node.js" intact.
_LEFT = r"(?<![\w+#])"
_RIGHT = r"(?![\w+#]|\.\w)"


@dataclass(frozen=True)
class Skill:
    name: str
    category: str


@dataclass(frozen=True)
class _Pattern:
    skill: Skill
    regex: re.Pattern[str]


@lru_cache(maxsize=1)
def load_taxonomy() -> dict[str, dict[str, list[str]]]:
    text = resources.files("resume_evaluator").joinpath("data/skills.json").read_text(encoding="utf-8")
    return json.loads(text)


@lru_cache(maxsize=1)
def _patterns() -> list[_Pattern]:
    out: list[_Pattern] = []
    for category, skills in load_taxonomy().items():
        for name, aliases in skills.items():
            # Only aliases are matched, never the display name, so an ambiguous
            # name ("Excel") can be listed with unambiguous aliases only.
            terms = sorted({a.lower() for a in aliases}, key=len, reverse=True)
            body = "|".join(re.escape(t).replace(r"\ ", r"[\s\-]+") for t in terms)
            # An optional plural "s" lets "vector database" match "vector databases".
            out.append(_Pattern(Skill(name, category), re.compile(f"{_LEFT}(?:{body})s?{_RIGHT}", re.IGNORECASE)))
    return out


def extract_skills(text: str) -> set[Skill]:
    """Return every taxonomy skill mentioned in ``text``."""
    return {p.skill for p in _patterns() if p.regex.search(text)}


def group_by_category(skills: Iterable[Skill]) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = {}
    for s in sorted(skills, key=lambda s: (s.category, s.name.lower())):
        grouped.setdefault(s.category, []).append(s.name)
    return grouped

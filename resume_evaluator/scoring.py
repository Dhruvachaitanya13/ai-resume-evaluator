"""Score a résumé against a job description.

The overall score blends three explainable parts:

* required-skill coverage (60%): taxonomy skills in the job description's
  required section that the résumé mentions
* preferred-skill coverage (15%): the same for "nice to have" lines
* text similarity (25%): TF-IDF cosine similarity by default, or sentence
  embeddings when ``RESUME_EVAL_EMBEDDINGS=1`` and the optional extra is
  installed

When a job description lists no preferred skills, that weight moves to
required coverage. An experience shortfall is reported, not hidden inside
the score.
"""

from __future__ import annotations

import os
import re
from dataclasses import asdict, dataclass, field

from .experience import required_years, years_of_experience
from .skills import Skill, extract_skills, group_by_category

W_REQUIRED, W_PREFERRED, W_SIMILARITY = 0.60, 0.15, 0.25
_PREFERRED_MARKERS = re.compile(
    r"\b(preferred|nice[\s-]to[\s-]have|bonus|a plus|is a plus|desirable|ideally|good to have)\b", re.IGNORECASE
)
_PREFERRED_HEADING = re.compile(
    r"^\s*(?:preferred|nice[\s-]to[\s-]have|bonus|good[\s-]to[\s-]have)\b[A-Za-z ]{0,40}:?\s*$", re.IGNORECASE
)
_HEADING = re.compile(r"^\s*[A-Z][A-Za-z /&]{2,40}:\s*$")


@dataclass
class Evaluation:
    score: int
    breakdown: dict[str, float]
    matched_required: list[str]
    missing_required: list[str]
    matched_preferred: list[str]
    missing_preferred: list[str]
    resume_skills: dict[str, list[str]]
    extra_skills: list[str]
    years_experience: float
    years_required: int | None
    similarity_method: str
    suggestions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def split_requirements(job_description: str) -> tuple[str, str]:
    """Split a job description into (required, preferred) text.

    A line is preferred when it carries a marker such as "nice to have", or
    when it sits under a heading such as "Preferred qualifications:".
    """
    required, preferred = [], []
    in_preferred = False
    for line in job_description.splitlines():
        if _PREFERRED_HEADING.match(line):
            in_preferred = True
            continue
        if _HEADING.match(line):
            in_preferred = False
        (preferred if in_preferred or _PREFERRED_MARKERS.search(line) else required).append(line)
    return "\n".join(required), "\n".join(preferred)


def _tfidf_similarity(a: str, b: str) -> float:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    matrix = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True).fit_transform([a, b])
    return float(cosine_similarity(matrix[0], matrix[1])[0][0])


def _embedding_similarity(a: str, b: str) -> float | None:
    try:
        from sentence_transformers import SentenceTransformer, util
    except ImportError:
        return None
    model = SentenceTransformer(os.environ.get("RESUME_EVAL_MODEL", "all-MiniLM-L6-v2"))
    emb = model.encode([a, b], normalize_embeddings=True)
    return float(util.cos_sim(emb[0], emb[1]))


def text_similarity(resume: str, job_description: str) -> tuple[float, str]:
    if os.environ.get("RESUME_EVAL_EMBEDDINGS") == "1":
        sim = _embedding_similarity(resume, job_description)
        if sim is not None:
            return max(0.0, sim), "embeddings"
    return _tfidf_similarity(resume, job_description), "tfidf"


def _names(skills: set[Skill]) -> list[str]:
    return sorted((s.name for s in skills), key=str.lower)


def evaluate(resume: str, job_description: str) -> Evaluation:
    if not resume.strip() or not job_description.strip():
        raise ValueError("Both the résumé and the job description need text.")

    req_text, pref_text = split_requirements(job_description)
    required = extract_skills(req_text)
    preferred = extract_skills(pref_text) - required
    have = extract_skills(resume)

    req_cov = len(required & have) / len(required) if required else 1.0
    pref_cov = len(preferred & have) / len(preferred) if preferred else None
    sim, method = text_similarity(resume, job_description)
    # TF-IDF cosine between two different documents rarely exceeds ~0.6, so
    # rescale it to use the full range before blending.
    sim_scaled = min(1.0, sim / 0.6) if method == "tfidf" else sim

    w_req = W_REQUIRED + (W_PREFERRED if pref_cov is None else 0.0)
    total = w_req * req_cov + W_PREFERRED * (pref_cov or 0.0) + W_SIMILARITY * sim_scaled

    yrs, yrs_req = years_of_experience(resume), required_years(job_description)
    ev = Evaluation(
        score=round(100 * total),
        breakdown={
            "required_coverage": round(req_cov, 3),
            "preferred_coverage": round(pref_cov, 3) if pref_cov is not None else None,
            "text_similarity": round(sim, 3),
        },
        matched_required=_names(required & have),
        missing_required=_names(required - have),
        matched_preferred=_names(preferred & have),
        missing_preferred=_names(preferred - have),
        resume_skills=group_by_category(have),
        extra_skills=_names(have - required - preferred),
        years_experience=yrs,
        years_required=yrs_req,
        similarity_method=method,
    )
    ev.suggestions = suggestions(ev)
    return ev


def suggestions(ev: Evaluation) -> list[str]:
    tips = []
    if ev.missing_required:
        top = ", ".join(ev.missing_required[:5])
        tips.append(
            f"The posting asks for {top}, which your résumé doesn't mention. "
            "If you have used them, name them in a bullet with the result you got."
        )
    if ev.missing_preferred:
        tips.append(f"Nice-to-haves you could add if true: {', '.join(ev.missing_preferred[:5])}.")
    if ev.years_required and ev.years_experience < ev.years_required:
        tips.append(
            f"The role asks for {ev.years_required}+ years; your dated roles add up to {ev.years_experience}. "
            "Add dates to every role, including internships and research, so nothing is missed."
        )
    if ev.breakdown["text_similarity"] < 0.15:
        tips.append("Your wording is far from the posting's. Mirror its terms where they honestly describe your work.")
    if not tips:
        tips.append("Strong match. Lead with the projects that use the posting's required skills.")
    return tips

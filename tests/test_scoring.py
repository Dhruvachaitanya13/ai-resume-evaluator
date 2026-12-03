import pytest

from resume_evaluator.scoring import evaluate, split_requirements

JD = """Data Engineer

Requirements:
- 3+ years of experience building data pipelines
- Python and SQL
- Apache Airflow and dbt
- Snowflake

Preferred qualifications:
- Apache Kafka
- Terraform
"""

STRONG = """EXPERIENCE
Data Engineer, Acme  Jan 2021 - Present
- Built Python and SQL data pipelines orchestrated with Airflow; modeled marts in dbt on Snowflake.
- Streamed events through Kafka.
"""

WEAK = """EXPERIENCE
Barista, Cafe  Jan 2025 - Present
- Made coffee and trained new staff.
"""


def test_split_requirements_uses_preferred_heading():
    required, preferred = split_requirements(JD)
    assert "Airflow" in required and "Kafka" not in required
    assert "Kafka" in preferred and "Terraform" in preferred


def test_strong_candidate_scores_high():
    ev = evaluate(STRONG, JD)
    assert ev.missing_required == []
    assert ev.matched_preferred == ["Apache Kafka"]
    assert ev.missing_preferred == ["Terraform"]
    assert ev.score >= 75


def test_weak_candidate_scores_low_and_gets_advice():
    ev = evaluate(WEAK, JD)
    assert ev.score < 25
    assert "Snowflake" in ev.missing_required
    assert any("years" in tip for tip in ev.suggestions)


def test_score_is_monotonic_in_skill_coverage():
    partial = "EXPERIENCE\nEngineer Jan 2021 - Present\nPython and SQL pipelines."
    assert evaluate(WEAK, JD).score < evaluate(partial, JD).score < evaluate(STRONG, JD).score


def test_no_preferred_section_moves_weight_to_required():
    ev = evaluate("Python and SQL", "Must know Python and SQL.")
    assert ev.breakdown["preferred_coverage"] is None
    assert ev.breakdown["required_coverage"] == 1.0
    assert ev.score >= 75


def test_empty_input_rejected():
    with pytest.raises(ValueError):
        evaluate("", JD)

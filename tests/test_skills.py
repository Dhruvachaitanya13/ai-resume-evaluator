from resume_evaluator.skills import extract_skills, group_by_category


def names(text):
    return {s.name for s in extract_skills(text)}


def test_finds_aliases_and_canonical_names():
    found = names("Built PySpark jobs on Databricks, orchestrated with Apache Airflow; models in sklearn.")
    assert {"Apache Spark", "Databricks", "Apache Airflow", "scikit-learn"} <= found


def test_symbols_in_names():
    found = names("Languages: C++, C#, Node.js and T-SQL.")
    assert {"C++", "C#", "Node.js", "SQL"} <= found


def test_no_substring_false_positives():
    found = names("JavaScript developer who will excel at the rest of the work, a good agent of change.")
    assert "Java" not in found
    assert "Excel" not in found
    assert "REST APIs" not in found
    assert "Go" not in found
    assert "AI Agents" not in found


def test_multiword_aliases_tolerate_hyphens_and_spacing():
    assert "LLM Evaluation" in names("Ran LLM-evaluation suites nightly")
    assert "RAG" in names("retrieval augmented   generation over contracts")


def test_group_by_category_is_sorted():
    grouped = group_by_category(extract_skills("Python, SQL, Docker, AWS"))
    assert grouped["languages"] == ["Python", "SQL"]
    assert grouped["cloud"] == ["AWS", "Docker"]

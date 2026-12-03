from datetime import date

from resume_evaluator.experience import required_years, years_of_experience

TODAY = date(2026, 12, 1)


def test_sums_ranges():
    text = "Data Engineer, Acme  Jan 2022 - Dec 2023\nAnalyst, Beta  Feb 2024 \u2013 Present"
    # 24 months + Feb 2024..Dec 2026 (35 months) = 59 months
    assert years_of_experience(text, TODAY) == 4.9


def test_overlaps_count_once():
    text = "Role A Jan 2020 - Dec 2021\nRole B (part time) Jun 2021 - Jun 2022"
    assert years_of_experience(text, TODAY) == 2.5


def test_numeric_and_year_only_formats():
    assert years_of_experience("Intern 06/2023 - 08/2023", TODAY) == 0.2  # 3 months
    assert years_of_experience("Engineer 2019 to 2020", TODAY) == 1.1


def test_education_dates_are_ignored():
    text = (
        "EXPERIENCE\nEngineer, Acme  Jan 2025 - Present\n"
        "EDUCATION\nM.S. Data Science  Sep 2024 - Jun 2026\nB.Tech  2018 - 2022\n"
        "SKILLS\nPython"
    )
    assert years_of_experience(text, TODAY) == 2.0


def test_future_ranges_are_ignored():
    assert years_of_experience("Offer: Jan 2030 - Dec 2031", TODAY) == 0.0


def test_required_years():
    assert required_years("Requirements: 5+ years of experience with Python") == 5
    assert required_years("3-5 years of professional data engineering experience") == 3
    assert required_years("We value curiosity.") is None

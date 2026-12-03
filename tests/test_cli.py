from resume_evaluator.cli import main


def test_cli_prints_score(tmp_path, capsys):
    resume = tmp_path / "cv.txt"
    job = tmp_path / "job.txt"
    resume.write_text("EXPERIENCE\nEngineer Jan 2022 - Present\nPython and SQL")
    job.write_text("Requirements: Python, SQL, Snowflake. 2+ years of experience.")
    assert main([str(resume), str(job)]) == 0
    out = capsys.readouterr().out
    assert "Match score:" in out and "missing: Snowflake" in out


def test_cli_reports_errors(tmp_path, capsys):
    assert main([str(tmp_path / "nope.pdf"), str(tmp_path / "job.txt")]) == 1
    assert "error:" in capsys.readouterr().err

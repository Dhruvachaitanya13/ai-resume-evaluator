# AI Resume Evaluator

[![CI](https://github.com/Dhruvachaitanya13/ai-resume-evaluator/actions/workflows/ci.yml/badge.svg)](https://github.com/Dhruvachaitanya13/ai-resume-evaluator/actions/workflows/ci.yml)

Score a résumé against a job description, see exactly which skills are missing, and get concrete next steps. Runs as a web app, a JSON API or a command-line tool.

![The web app scoring a data-engineering résumé against a sample posting](docs/screenshot.png)

## What it does

- **Reads PDF, DOCX and TXT résumés** (5 MB limit). Scanned PDFs without a text layer are rejected with a clear message.
- **Extracts skills against a curated taxonomy** of 80+ skills in 8 categories (languages, data engineering, databases, cloud, ML/AI, analytics, backend, practices). Matching uses aliases with symbol-aware word boundaries, so `PySpark` counts as Apache Spark, `C++` and `Node.js` are found, and `Java` is not found inside `JavaScript`. Ambiguous words (`excel at`, `the rest of`) don't count.
- **Separates required from preferred skills** using the posting's own structure: "Preferred qualifications:" headings and "nice to have" / "a plus" lines.
- **Estimates years of experience** from dated roles (`Jan 2022 – Present`, `06/2023 - 08/2023`, `2019 to 2020`), counting overlapping roles once and ignoring Education sections so degree dates aren't counted as work. Compares it with the posting's "N+ years" requirement.
- **Explains the score**, never just a number:

  | Part | Weight |
  |---|---|
  | Required-skill coverage | 60% |
  | Preferred-skill coverage | 15% (moves to required when the posting lists none) |
  | Wording similarity, TF-IDF cosine (or sentence embeddings, optional) | 25% |

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

uvicorn resume_evaluator.api:app --reload      # web app at http://localhost:8000
resume-eval resume.pdf job.txt                 # command line
resume-eval resume.pdf job.txt --json          # full result as JSON
```

With Docker:

```bash
docker build -t resume-evaluator .
docker run -p 8000:8000 resume-evaluator
```

### Optional: semantic similarity

```bash
pip install -e ".[embeddings]"
RESUME_EVAL_EMBEDDINGS=1 uvicorn resume_evaluator.api:app
```

Uses `all-MiniLM-L6-v2` by default (set `RESUME_EVAL_MODEL` to change it). Falls back to TF-IDF when the extra isn't installed.

## API

| Method | Path | Body | Returns |
|---|---|---|---|
| `GET` | `/health` | | `{"status": "ok", "version": ...}` |
| `POST` | `/api/evaluate` | multipart: `resume` (file), `job_description` (text) | evaluation |
| `POST` | `/api/evaluate/text` | JSON: `{"resume": ..., "job_description": ...}` | evaluation |

Interactive docs at `/docs`. Errors: `415` unsupported or unreadable file, `413` job description too long, `422` empty input. Every response carries an `X-Response-Time-ms` header, and requests are logged with method, path, status and latency.

Example response (trimmed):

```json
{
  "score": 48,
  "breakdown": {"required_coverage": 0.667, "preferred_coverage": 0.25, "text_similarity": 0.1},
  "missing_required": ["Apache Airflow", "dbt", "Snowflake"],
  "missing_preferred": ["Apache Kafka", "RAG", "Terraform"],
  "years_experience": 1.5,
  "years_required": 2,
  "suggestions": ["The posting asks for Apache Airflow, dbt, Snowflake, ..."]
}
```

## Project layout

```
resume_evaluator/
  parsing.py      PDF / DOCX / TXT text extraction and limits
  skills.py       taxonomy loading and alias matching
  data/skills.json
  experience.py   date-range parsing and years of experience
  scoring.py      required/preferred split, similarity, score, suggestions
  api.py          FastAPI app, request timing and logging
  cli.py          resume-eval command
  templates/index.html
tests/            28 tests: skills, experience, scoring, API (all file types), CLI
```

## Development

```bash
ruff check . && ruff format --check .
pytest
```

CI runs lint and tests on Python 3.10 and 3.13, then builds the Docker image and smoke-tests `/health`.

## Limitations

- Skill matching is lexical. A skill described without its name ("wrote DAGs for our scheduler") isn't counted; the optional embedding similarity partly covers this.
- Years of experience come from date ranges only. Undated roles aren't counted, and the tool says so in its suggestions.
- The score measures fit to one posting's wording and skills, not candidate quality.

## License

MIT

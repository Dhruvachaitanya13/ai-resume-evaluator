"""Command line: resume-eval resume.pdf job.txt [--json]"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .parsing import UnsupportedFile, extract_text
from .scoring import evaluate


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="resume-eval", description=__doc__)
    parser.add_argument("resume", type=Path, help="PDF, DOCX or TXT résumé")
    parser.add_argument("job", type=Path, help="text file with the job description")
    parser.add_argument("--json", action="store_true", help="print the full result as JSON")
    args = parser.parse_args(argv)

    try:
        resume = extract_text(args.resume.name, args.resume.read_bytes())
        result = evaluate(resume, args.job.read_text(encoding="utf-8"))
    except (OSError, UnsupportedFile, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
        return 0
    print(f"Match score: {result.score}/100")
    print(f"Required skills: {len(result.matched_required)} matched, {len(result.missing_required)} missing")
    if result.missing_required:
        print("  missing: " + ", ".join(result.missing_required))
    exp = f"{result.years_experience} years in dated roles"
    if result.years_required:
        exp += f" (posting asks for {result.years_required}+)"
    print("Experience: " + exp)
    for tip in result.suggestions:
        print("- " + tip)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""HTTP API and web UI."""

from __future__ import annotations

import logging
import time
from importlib import resources

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from . import __version__
from .parsing import MAX_BYTES, UnsupportedFile, extract_text
from .scoring import evaluate

log = logging.getLogger("resume_evaluator")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

app = FastAPI(
    title="AI Resume Evaluator",
    version=__version__,
    description="Score a résumé against a job description and explain the gaps.",
)

MAX_JD_CHARS = 20_000


class TextEvaluation(BaseModel):
    resume: str = Field(..., min_length=1, max_length=60_000)
    job_description: str = Field(..., min_length=1, max_length=MAX_JD_CHARS)


@app.middleware("http")
async def timing(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    ms = (time.perf_counter() - start) * 1000
    response.headers["X-Response-Time-ms"] = f"{ms:.1f}"
    log.info("%s %s %s %.1fms", request.method, request.url.path, response.status_code, ms)
    return response


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": __version__}


@app.post("/api/evaluate/text")
def evaluate_text(body: TextEvaluation) -> dict:
    try:
        return evaluate(body.resume, body.job_description).to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/evaluate")
async def evaluate_file(resume: UploadFile = File(...), job_description: str = Form(...)) -> dict:
    if len(job_description) > MAX_JD_CHARS:
        raise HTTPException(status_code=413, detail="Job description is too long.")
    data = await resume.read(MAX_BYTES + 1)
    try:
        text = extract_text(resume.filename or "", data)
        return evaluate(text, job_description).to_dict()
    except UnsupportedFile as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return resources.files("resume_evaluator").joinpath("templates/index.html").read_text(encoding="utf-8")

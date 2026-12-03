"""Text extraction from uploaded résumés (PDF, DOCX, TXT)."""

from __future__ import annotations

import io
import re

MAX_BYTES = 5 * 1024 * 1024
SUPPORTED = {".pdf", ".docx", ".txt", ".md"}


class UnsupportedFile(ValueError):
    """The upload is not a supported, readable résumé."""


def _ext(filename: str) -> str:
    dot = filename.rfind(".")
    return filename[dot:].lower() if dot != -1 else ""


def extract_text(filename: str, data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise UnsupportedFile("File is larger than 5 MB.")
    ext = _ext(filename)
    if ext not in SUPPORTED:
        raise UnsupportedFile(f"Unsupported file type '{ext or filename}'. Use PDF, DOCX or TXT.")

    if ext == ".pdf":
        from pypdf import PdfReader
        from pypdf.errors import PdfReadError

        try:
            reader = PdfReader(io.BytesIO(data))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        except PdfReadError as exc:
            raise UnsupportedFile("Could not read this PDF.") from exc
    elif ext == ".docx":
        from docx import Document

        try:
            doc = Document(io.BytesIO(data))
        except Exception as exc:  # python-docx raises several unrelated types
            raise UnsupportedFile("Could not read this DOCX file.") from exc
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        text = "\n".join(parts)
    else:
        text = data.decode("utf-8", errors="replace")

    text = normalize(text)
    if not text:
        raise UnsupportedFile("No text found. Scanned PDFs need OCR first.")
    return text


def normalize(text: str) -> str:
    text = text.replace("\u00a0", " ").replace("\u2022", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()

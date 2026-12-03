import io

import pytest
from docx import Document
from fastapi.testclient import TestClient

from resume_evaluator.api import app
from resume_evaluator.parsing import UnsupportedFile, extract_text

client = TestClient(app)
JD = "Requirements: Python, SQL and Docker.\nNice to have: Kubernetes."


def minimal_pdf(text: str) -> bytes:
    """A one-page PDF with a single line of Helvetica text."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = io.BytesIO(), []
    out.write(b"%PDF-1.4\n")
    for i, obj in enumerate(objects, 1):
        offsets.append(out.tell())
        out.write(f"{i} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = out.tell()
    out.write(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode())
    for off in offsets:
        out.write(f"{off:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode())
    return out.getvalue()


def docx_bytes(text: str) -> bytes:
    doc = Document()
    doc.add_paragraph(text)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_health():
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"
    assert "X-Response-Time-ms" in r.headers


def test_index_serves_ui():
    r = client.get("/")
    assert r.status_code == 200 and "AI Resume Evaluator" in r.text


def test_evaluate_text():
    r = client.post("/api/evaluate/text", json={"resume": "Python, SQL, Docker", "job_description": JD})
    body = r.json()
    assert r.status_code == 200
    assert body["missing_required"] == []
    assert body["missing_preferred"] == ["Kubernetes"]


@pytest.mark.parametrize(
    "name,data",
    [
        ("cv.pdf", minimal_pdf("Python and SQL engineer using Docker")),
        ("cv.docx", docx_bytes("Python and SQL engineer using Docker")),
        ("cv.txt", b"Python and SQL engineer using Docker"),
    ],
)
def test_evaluate_upload_each_format(name, data):
    r = client.post("/api/evaluate", files={"resume": (name, data)}, data={"job_description": JD})
    assert r.status_code == 200, r.text
    assert r.json()["matched_required"] == ["Docker", "Python", "SQL"]


def test_rejects_unsupported_type():
    r = client.post("/api/evaluate", files={"resume": ("cv.png", b"\x89PNG")}, data={"job_description": JD})
    assert r.status_code == 415


def test_rejects_corrupt_pdf():
    with pytest.raises(UnsupportedFile):
        extract_text("cv.pdf", b"%PDF-1.4 not really")


def test_rejects_empty_text():
    r = client.post("/api/evaluate", files={"resume": ("cv.txt", b"   ")}, data={"job_description": JD})
    assert r.status_code == 415

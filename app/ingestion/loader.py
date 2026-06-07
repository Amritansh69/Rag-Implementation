from __future__ import annotations

import io
from pathlib import Path

try:
    from pypdf import PdfReader
    _PDF_AVAILABLE = True
except ImportError:
    _PDF_AVAILABLE = False


SUPPORTED_EXTENSIONS = {".md", ".txt", ".pdf"}


def _extract_pdf_text(content: bytes) -> str:
    """Extract plain text from PDF bytes using pypdf."""
    if not _PDF_AVAILABLE:
        raise RuntimeError(
            "pypdf is not installed. Run: pip install pypdf>=4.0.0"
        )
    reader = PdfReader(io.BytesIO(content))
    parts: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        parts.append(text)
    return "\n\n".join(parts)


def load_from_bytes(filename: str, content: bytes) -> dict:
    """Load a single document from raw bytes (used by the upload endpoint).

    Returns the same shape as the dicts produced by ``load_documents()``.
    The product name is derived from the filename stem.
    """
    suffix = Path(filename).suffix.lower()
    stem = Path(filename).stem

    if suffix == ".pdf":
        text = _extract_pdf_text(content)
    else:
        text = content.decode("utf-8", errors="replace")

    return {
        "text": text,
        "product": stem,
        "doc_name": stem,
        "source": filename,
    }


def load_documents(docs_path: str | Path) -> list[dict]:
    root = Path(docs_path)
    if not root.exists():
        return []

    documents: list[dict] = []
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
            content = path.read_bytes()
            suffix = path.suffix.lower()
            if suffix == ".pdf":
                text = _extract_pdf_text(content)
            else:
                text = content.decode("utf-8", errors="replace")
            product = path.parent.name
            documents.append(
                {
                    "text": text,
                    "product": product,
                    "doc_name": path.stem,
                    "source": str(path),
                }
            )
    return documents

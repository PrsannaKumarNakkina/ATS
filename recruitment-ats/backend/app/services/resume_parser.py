from pathlib import Path


def extract_text(file_path: Path) -> str:
    """Extract plain text from a PDF resume. Falls back to empty string on error."""
    try:
        import pdfplumber
        with pdfplumber.open(file_path) as pdf:
            pages = [page.extract_text() or "" for page in pdf.pages]
        return "\n".join(pages).strip()
    except Exception:
        return ""

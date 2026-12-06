import csv
import io

ALLOWED_MIME_TYPES = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "text/plain": "txt",
    "text/csv": "csv",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
}


def extract_text(content: bytes, mime_type: str) -> str:
    kind = ALLOWED_MIME_TYPES.get(mime_type)
    if kind == "pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(content))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if kind == "docx":
        from docx import Document as DocxDocument

        doc = DocxDocument(io.BytesIO(content))
        return "\n".join(p.text for p in doc.paragraphs)
    if kind == "txt":
        return content.decode("utf-8", errors="replace")
    if kind == "csv":
        text_io = io.StringIO(content.decode("utf-8", errors="replace"))
        rows = list(csv.reader(text_io))
        return "\n".join(", ".join(row) for row in rows)
    if kind == "xlsx":
        from openpyxl import load_workbook

        wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        lines = []
        for sheet in wb.worksheets:
            for row in sheet.iter_rows(values_only=True):
                lines.append(", ".join(str(c) for c in row if c is not None))
        return "\n".join(lines)
    raise ValueError(f"Unsupported mime type: {mime_type}")


def chunk_text(text: str, chunk_size: int = 1800, overlap: int = 200) -> list[str]:
    """Approximate token-based chunking by characters (~4 chars/token)."""
    text = text.strip()
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = end - overlap
    return chunks

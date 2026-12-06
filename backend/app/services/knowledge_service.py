import hashlib
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings import get_embedding_provider
from app.core.config import settings
from app.models.knowledge import Document, DocumentChunk
from app.services.document_extraction import ALLOWED_MIME_TYPES, chunk_text, extract_text

MAX_UPLOAD_BYTES = settings.max_upload_mb * 1024 * 1024


class UnsupportedFileError(Exception):
    pass


class FileTooLargeError(Exception):
    pass


async def save_and_queue_document(
    db: AsyncSession,
    organization_id: uuid.UUID,
    uploaded_by: uuid.UUID,
    collection_id: uuid.UUID | None,
    filename: str,
    mime_type: str,
    content: bytes,
) -> Document:
    if mime_type not in ALLOWED_MIME_TYPES:
        raise UnsupportedFileError(f"Unsupported file type: {mime_type}")
    if len(content) > MAX_UPLOAD_BYTES:
        raise FileTooLargeError(f"File exceeds max upload size of {settings.max_upload_mb}MB")

    storage_dir = Path(settings.storage_dir) / str(organization_id)
    storage_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4()}_{Path(filename).name}"
    storage_path = storage_dir / stored_name
    storage_path.write_bytes(content)

    document = Document(
        organization_id=organization_id,
        collection_id=collection_id,
        uploaded_by=uploaded_by,
        filename=filename,
        mime_type=mime_type,
        size_bytes=len(content),
        storage_path=str(storage_path),
        status="pending",
        checksum=hashlib.sha256(content).hexdigest(),
    )
    db.add(document)
    await db.flush()
    return document


async def process_document(db: AsyncSession, document: Document) -> None:
    """Synchronous-in-process pipeline: extract -> chunk -> embed -> store.
    Runs inline for this build (see DEVELOPMENT_STATUS.md); a production
    deployment would move this to a background worker queue."""
    document.status = "processing"
    await db.flush()
    try:
        content = Path(document.storage_path).read_bytes()
        text = extract_text(content, document.mime_type)
        pieces = chunk_text(text)
        if not pieces:
            document.status = "failed"
            document.error = "No extractable text found"
            await db.flush()
            return

        provider, is_semantic = get_embedding_provider()
        vectors = await provider.embed(pieces)

        for idx, (piece, vector) in enumerate(zip(pieces, vectors)):
            db.add(
                DocumentChunk(
                    document_id=document.id,
                    chunk_index=idx,
                    content=piece,
                    token_count=len(piece) // 4,
                    embedding=vector,
                )
            )
        document.status = "ready"
        document.error = None if is_semantic else "indexed with non-semantic fallback embeddings (no VOYAGE_API_KEY configured)"
        await db.flush()
    except Exception as exc:  # noqa: BLE001 - we want to persist any failure reason
        document.status = "failed"
        document.error = str(exc)
        await db.flush()


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = sum(x * x for x in a) ** 0.5
    norm_b = sum(y * y for y in b) ** 0.5
    if not norm_a or not norm_b:
        return 0.0
    return dot / (norm_a * norm_b)


async def search_chunks(
    db: AsyncSession, organization_id: uuid.UUID, query: str, limit: int = 5
) -> list[tuple[DocumentChunk, float]]:
    """Cosine similarity computed in Python (no pgvector on this install —
    see app/models/knowledge.py). Fine at this build's document volume;
    would move to pgvector/HNSW in a production deployment."""
    provider, _ = get_embedding_provider()
    [query_vector] = await provider.embed([query])

    rows = (
        await db.execute(
            select(DocumentChunk)
            .join(Document, Document.id == DocumentChunk.document_id)
            .where(
                Document.organization_id == organization_id,
                Document.status == "ready",
                DocumentChunk.embedding.is_not(None),
            )
        )
    ).scalars().all()

    scored = [(chunk, _cosine_similarity(query_vector, chunk.embedding)) for chunk in rows]
    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored[:limit]

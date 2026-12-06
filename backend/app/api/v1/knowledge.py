import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import RequestContext, require_permission
from app.models.audit import AuditEvent
from app.models.knowledge import Collection, Document
from app.repositories.base import TenantScopedRepository
from app.schemas.knowledge import CollectionCreate, CollectionOut, DocumentOut, SearchRequest, SearchResultItem
from app.services.knowledge_service import (
    FileTooLargeError,
    UnsupportedFileError,
    process_document,
    save_and_queue_document,
    search_chunks,
)

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


class CollectionRepo(TenantScopedRepository[Collection]):
    model = Collection


class DocumentRepo(TenantScopedRepository[Document]):
    model = Document


@router.get("/collections", response_model=list[CollectionOut])
async def list_collections(ctx: RequestContext = Depends(require_permission("knowledge.read")), db: AsyncSession = Depends(get_db)):
    return await CollectionRepo(db, ctx.organization_id).list(limit=200)


@router.post("/collections", response_model=CollectionOut, status_code=201)
async def create_collection(
    payload: CollectionCreate,
    ctx: RequestContext = Depends(require_permission("knowledge.write")),
    db: AsyncSession = Depends(get_db),
):
    collection = Collection(**payload.model_dump())
    await CollectionRepo(db, ctx.organization_id).add(collection)
    await db.commit()
    return collection


@router.post("/documents", response_model=DocumentOut, status_code=201)
async def upload_document(
    collection_id: uuid.UUID | None = None,
    file: UploadFile = File(...),
    ctx: RequestContext = Depends(require_permission("knowledge.write")),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    try:
        document = await save_and_queue_document(
            db, ctx.organization_id, ctx.user.id, collection_id, file.filename, file.content_type, content
        )
    except UnsupportedFileError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    except FileTooLargeError as exc:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, str(exc))

    await process_document(db, document)
    db.add(
        AuditEvent(
            organization_id=ctx.organization_id,
            actor_user_id=ctx.user.id,
            action="document.uploaded",
            target_type="document",
            target_id=str(document.id),
        )
    )
    await db.commit()
    return document


@router.get("/documents/{document_id}", response_model=DocumentOut)
async def get_document(
    document_id: uuid.UUID,
    ctx: RequestContext = Depends(require_permission("knowledge.read")),
    db: AsyncSession = Depends(get_db),
):
    doc = await DocumentRepo(db, ctx.organization_id).get(document_id)
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    return doc


@router.delete("/documents/{document_id}", status_code=204)
async def delete_document(
    document_id: uuid.UUID,
    ctx: RequestContext = Depends(require_permission("knowledge.write")),
    db: AsyncSession = Depends(get_db),
):
    repo = DocumentRepo(db, ctx.organization_id)
    doc = await repo.get(document_id)
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    await repo.delete(doc)
    db.add(
        AuditEvent(
            organization_id=ctx.organization_id,
            actor_user_id=ctx.user.id,
            action="document.deleted",
            target_type="document",
            target_id=str(document_id),
        )
    )
    await db.commit()


@router.post("/search", response_model=list[SearchResultItem])
async def search(
    payload: SearchRequest,
    ctx: RequestContext = Depends(require_permission("knowledge.read")),
    db: AsyncSession = Depends(get_db),
):
    results = await search_chunks(db, ctx.organization_id, payload.query, payload.limit)
    return [
        SearchResultItem(document_id=chunk.document_id, chunk_id=chunk.id, content=chunk.content, score=score)
        for chunk, score in results
    ]


@router.post("/reindex/{document_id}", response_model=DocumentOut)
async def reindex(
    document_id: uuid.UUID,
    ctx: RequestContext = Depends(require_permission("knowledge.write")),
    db: AsyncSession = Depends(get_db),
):
    doc = await DocumentRepo(db, ctx.organization_id).get(document_id)
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    from sqlalchemy import delete as sa_delete

    from app.models.knowledge import DocumentChunk

    await db.execute(sa_delete(DocumentChunk).where(DocumentChunk.document_id == document_id))
    await process_document(db, doc)
    await db.commit()
    return doc

import hashlib
import io

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from sqlalchemy import text as sa_text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal, get_db
from app.core.logging_config import logger
from app.models.document import Document, DocumentChunk
from app.models.schemas import DocumentUploadResponse
from app.rag.embeddings import embed_texts_batch
from app.utils.chunker import count_tokens, split_text
from app.utils.language_detect import detect_language

router = APIRouter()


def extract_text(content: bytes, filename: str) -> str:
    if filename.endswith(".txt"):
        return content.decode("utf-8", errors="replace")

    if filename.endswith(".pdf"):
        try:
            import pypdf
            reader = pypdf.PdfReader(io.BytesIO(content))
            return "\n".join(
                page.extract_text() or "" for page in reader.pages
            )
        except ImportError:
            return content.decode("utf-8", errors="replace")

    if filename.endswith((".docx", ".doc")):
        try:
            import docx
            doc = docx.Document(io.BytesIO(content))
            return "\n".join(p.text for p in doc.paragraphs)
        except ImportError:
            return content.decode("utf-8", errors="replace")

    return content.decode("utf-8", errors="replace")


async def ingest_document(document_id: int, raw_text: str) -> None:
    """Ingest a document in its own DB session (safe to call from BackgroundTasks)."""
    async with AsyncSessionLocal() as db:
        try:
            language = detect_language(raw_text)
            chunks = split_text(raw_text)

            if not chunks:
                logger.warning("No chunks produced for document_id=%d", document_id)
                return

            embeddings = await embed_texts_batch(chunks)

            for i, (chunk_text, embedding) in enumerate(zip(chunks, embeddings)):
                chunk = DocumentChunk(
                    document_id=document_id,
                    chunk_index=i,
                    text=chunk_text,
                    language=language,
                    embedding=embedding,
                    token_count=count_tokens(chunk_text),
                )
                db.add(chunk)

            await db.execute(
                sa_text(
                    "UPDATE documents SET total_chunks = :n, language = :lang WHERE id = :id"
                ),
                {"n": len(chunks), "lang": language, "id": document_id},
            )
            await db.commit()
            logger.info(
                "Ingested document_id=%d chunks=%d lang=%s", document_id, len(chunks), language
            )
        except Exception as exc:
            await db.rollback()
            logger.error("Ingest failed for document_id=%d: %s", document_id, exc)


@router.post("/documents/upload", response_model=DocumentUploadResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    file: UploadFile = File(...),
):
    content = await file.read()
    if len(content) > 50 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large (max 50 MB)")

    content_hash = hashlib.sha256(content).hexdigest()

    existing = await db.execute(
        sa_text("SELECT id FROM documents WHERE content_hash = :h"),
        {"h": content_hash},
    )
    if existing.scalar():
        raise HTTPException(status_code=409, detail="Document already ingested")

    raw_text = extract_text(content, file.filename or "upload.txt")
    language = detect_language(raw_text)

    doc = Document(
        filename=file.filename or "upload.txt",
        language=language,
        content_hash=content_hash,
    )
    db.add(doc)
    await db.flush()
    document_id = doc.id
    await db.commit()

    # Pass only serialisable args — background task creates its own session
    background_tasks.add_task(ingest_document, document_id, raw_text)

    return DocumentUploadResponse(
        document_id=document_id,
        filename=file.filename or "upload.txt",
        language=language,
        total_chunks=0,
        message="Document accepted for processing",
    )


@router.get("/documents")
async def list_documents(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        sa_text(
            "SELECT id, filename, language, total_chunks, created_at "
            "FROM documents ORDER BY created_at DESC LIMIT 100"
        )
    )
    rows = [dict(r._mapping) for r in result]
    return {"documents": rows, "total": len(rows)}


@router.get("/documents/{document_id}/status")
async def document_status(document_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        sa_text("SELECT total_chunks FROM documents WHERE id = :id"),
        {"id": document_id},
    )
    row = result.scalar()
    if row is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"document_id": document_id, "total_chunks": row, "ready": row > 0}


@router.delete("/documents/{document_id}")
async def delete_document(document_id: int, db: AsyncSession = Depends(get_db)):
    await db.execute(
        sa_text("DELETE FROM document_chunks WHERE document_id = :id"),
        {"id": document_id},
    )
    result = await db.execute(
        sa_text("DELETE FROM documents WHERE id = :id RETURNING id"),
        {"id": document_id},
    )
    if not result.scalar():
        raise HTTPException(status_code=404, detail="Document not found")
    await db.commit()
    return {"message": f"Document {document_id} deleted"}

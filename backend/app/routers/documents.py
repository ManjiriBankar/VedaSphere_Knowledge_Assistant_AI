import os
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from app.database import get_db
from app.models.user import User
from app.models.project import Project
from app.schemas.document import DocumentResponse
from app.utils.auth import get_current_user, get_admin_user
from app.services.document_service import (
    save_upload_file,
    process_and_index_document,
    get_project_documents,
)
from app.services.sensitive_scanner import scan_document, redact_text, extract_plain_text

router = APIRouter(tags=["Documents"])


async def verify_project_exists(project_id: int, db: AsyncSession) -> Project:
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


async def verify_project_owned_by_admin(project_id: int, admin: User, db: AsyncSession) -> Project:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.created_by == admin.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


# ── Admin-only: scan document for sensitive data before upload ─────────────────

@router.post("/projects/{project_id}/scan")
async def scan_for_sensitive_data(
    project_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Save the file temporarily, scan it for sensitive data, return findings.
    The file stays on disk so the subsequent upload call can reuse it.
    Returns: { findings: [...], temp_path: "..." }
    """
    await verify_project_owned_by_admin(project_id, current_user, db)

    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    # Save to a temp location for scanning
    filepath, _ = await save_upload_file(file, project_id)

    findings = scan_document(filepath)

    return {
        "findings": findings,
        "has_sensitive_data": len(findings) > 0,
        "temp_path": filepath,
        "filename": file.filename,
    }


# ── Admin-only: upload (and optionally redact) document ───────────────────────

@router.post(
    "/projects/{project_id}/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    project_id: int,
    file: UploadFile = File(...),
    redact: bool = Query(False, description="Redact sensitive data before indexing"),
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    await verify_project_owned_by_admin(project_id, current_user, db)

    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    filepath, file_size = await save_upload_file(file, project_id)

    # If redact=true, overwrite the saved file with redacted content
    if redact:
        from pathlib import Path
        ext = Path(filepath).suffix.lower()
        if ext == ".txt":
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                original = f.read()
            redacted = redact_text(original)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(redacted)
        # For PDF/DOCX we redact at the extracted-text level inside the processor
        # by passing a flag — handled in process_and_index_document

    try:
        doc = await process_and_index_document(
            filepath=filepath,
            project_id=project_id,
            db=db,
            filename=file.filename,
            file_size=file_size,
            redact=redact,
        )
    except Exception as e:
        if os.path.exists(filepath):
            os.remove(filepath)
        raise HTTPException(status_code=500, detail=f"Failed to process document: {str(e)}")

    return doc


# ── All authenticated users: list documents ───────────────────────────────────

@router.get("/projects/{project_id}/documents", response_model=List[DocumentResponse])
async def list_documents(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await verify_project_exists(project_id, db)
    docs = await get_project_documents(project_id, db)
    return docs

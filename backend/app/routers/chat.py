from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from typing import List, Optional, Dict, Any
from app.database import get_db
from app.models.user import User
from app.models.project import Project
from app.models.project_access import ProjectAccess
from app.models.chat import Chat
from app.schemas.chat import ChatRequest, ChatResponse
from app.utils.auth import get_current_user, get_admin_user
from app.rag.rag_pipeline import run_rag_query

router = APIRouter(tags=["Chat"])


async def verify_project_access(project_id: int, current_user: User, db: AsyncSession) -> Project:
    """
    Admins can access their own projects.
    Regular users can only access projects they have been explicitly granted access to.
    """
    if current_user.role == "admin":
        result = await db.execute(
            select(Project).where(
                Project.id == project_id,
                Project.created_by == current_user.id,
            )
        )
        project = result.scalar_one_or_none()
    else:
        result = await db.execute(
            select(Project)
            .join(ProjectAccess, ProjectAccess.project_id == Project.id)
            .where(Project.id == project_id, ProjectAccess.user_id == current_user.id)
        )
        project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=403, detail="You don't have access to this project")
    return project


@router.post("/chat/{project_id}", response_model=ChatResponse)
async def chat(
    project_id: int,
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await verify_project_access(project_id, current_user, db)

    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    # Run RAG pipeline - ONLY accesses project's isolated collection
    result = await run_rag_query(project_id=project_id, question=request.question)

    # Save to PostgreSQL (including evaluation scores)
    chat_record = Chat(
        project_id=project_id,
        user_id=current_user.id,
        question=request.question,
        answer=result["answer"],
        sources=result["sources"],
        evaluation=result.get("evaluation"),
    )
    db.add(chat_record)
    await db.commit()
    await db.refresh(chat_record)

    return chat_record


@router.get("/chat/history/{project_id}", response_model=List[ChatResponse])
async def get_chat_history(
    project_id: int,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await verify_project_access(project_id, current_user, db)

    result = await db.execute(
        select(Chat)
        .where(Chat.project_id == project_id, Chat.user_id == current_user.id)
        .order_by(Chat.created_at.asc())
        .limit(limit)
    )
    return result.scalars().all()


@router.get("/chat/evaluation/{project_id}")
async def get_evaluation_analytics(
    project_id: int,
    limit: int = 20,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Admin-only. Returns aggregated RAG evaluation metrics for a project.

    Includes:
    - Per-query scores (context_precision, context_recall, answer_relevance, overall)
    - Project-level averages across the last `limit` evaluated queries
    - Count of queries with/without evaluation data
    """
    await verify_project_access(project_id, current_user, db)

    result = await db.execute(
        select(Chat)
        .where(
            Chat.project_id == project_id,
            Chat.evaluation.isnot(None),
        )
        .order_by(Chat.created_at.desc())
        .limit(limit)
    )
    chats = result.scalars().all()

    if not chats:
        return {
            "project_id": project_id,
            "evaluated_queries": 0,
            "averages": {
                "context_precision": None,
                "context_recall": None,
                "answer_relevance": None,
                "overall_score": None,
            },
            "queries": [],
        }

    # Collect per-query data and compute running totals
    queries = []
    totals: Dict[str, list] = {
        "context_precision": [],
        "context_recall": [],
        "answer_relevance": [],
        "overall_score": [],
    }

    for chat in chats:
        ev = chat.evaluation or {}
        cp = (ev.get("context_precision") or {}).get("score")
        cr = (ev.get("context_recall") or {}).get("score")
        ar = (ev.get("answer_relevance") or {}).get("score")
        ov = ev.get("overall_score")

        if cp is not None: totals["context_precision"].append(cp)
        if cr is not None: totals["context_recall"].append(cr)
        if ar is not None: totals["answer_relevance"].append(ar)
        if ov is not None: totals["overall_score"].append(ov)

        queries.append({
            "chat_id": chat.id,
            "question": chat.question,
            "created_at": chat.created_at.isoformat(),
            "scores": {
                "context_precision": cp,
                "context_recall": cr,
                "answer_relevance": ar,
                "overall_score": ov,
            },
            "reasoning": {
                "context_precision": (ev.get("context_precision") or {}).get("reasoning"),
                "context_recall":    (ev.get("context_recall")    or {}).get("reasoning"),
                "answer_relevance":  (ev.get("answer_relevance")  or {}).get("reasoning"),
            },
        })

    def _avg(vals: list) -> Optional[float]:
        return round(sum(vals) / len(vals), 3) if vals else None

    return {
        "project_id": project_id,
        "evaluated_queries": len(chats),
        "averages": {
            "context_precision": _avg(totals["context_precision"]),
            "context_recall":    _avg(totals["context_recall"]),
            "answer_relevance":  _avg(totals["answer_relevance"]),
            "overall_score":     _avg(totals["overall_score"]),
        },
        "queries": queries,
    }

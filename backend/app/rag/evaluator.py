"""
RAG Evaluation Layer
====================
Computes three metrics for every query using LLM-as-judge:

  1. Context Precision  — of the retrieved chunks, how many are actually
                          relevant to the question? (precision = signal / noise)

  2. Context Recall     — does the retrieved context contain enough information
                          to fully answer the question? (coverage / completeness)

  3. Answer Relevance   — how well does the generated answer address the
                          question, based solely on the question + answer?

All three scores are 0.0 – 1.0.  The LLM returns a JSON object with scores
and short reasoning strings so the evaluation is auditable.

Design notes
------------
- Each metric is a separate LLM call so failures are isolated.
- All calls run concurrently via asyncio.gather() to minimise latency.
- Uses the same LLM that answered the question (get_llm()) so no extra
  API key or model is needed.
- On any failure the metric falls back to None rather than crashing the chat.
"""

import json
import asyncio
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


# ── Prompt templates ──────────────────────────────────────────────────────────

_CONTEXT_PRECISION_PROMPT = """\
You are a RAG evaluation assistant. Your task is to measure Context Precision.

Definition: Context Precision measures what fraction of the retrieved context
chunks are actually relevant to answering the question. It penalises noise —
chunks that were retrieved but contribute nothing to the answer.

Question:
{question}

Retrieved Context Chunks (each chunk separated by "---"):
{context}

Instructions:
- Read each chunk and decide if it is relevant to the question (YES/NO).
- A chunk is relevant if it contains information that helps answer the question.
- Compute: precision = (number of relevant chunks) / (total chunks).
- Round the score to 2 decimal places.
- Provide a brief reasoning (1-2 sentences).

Respond with ONLY valid JSON in this exact format:
{{
  "score": <float between 0.0 and 1.0>,
  "relevant_chunks": <int>,
  "total_chunks": <int>,
  "reasoning": "<brief explanation>"
}}"""


_CONTEXT_RECALL_PROMPT = """\
You are a RAG evaluation assistant. Your task is to measure Context Recall.

Definition: Context Recall measures how completely the retrieved context covers
the information needed to fully answer the question. A score of 1.0 means the
context contains everything needed; 0.0 means it is completely insufficient.

Question:
{question}

Generated Answer:
{answer}

Retrieved Context (what was available to generate the answer):
{context}

Instructions:
- Identify the key claims or facts in the Generated Answer.
- For each claim, check whether it is supported by the Retrieved Context.
- Compute: recall = (claims supported by context) / (total claims in answer).
- Round the score to 2 decimal places.
- Provide a brief reasoning (1-2 sentences).

Respond with ONLY valid JSON in this exact format:
{{
  "score": <float between 0.0 and 1.0>,
  "supported_claims": <int>,
  "total_claims": <int>,
  "reasoning": "<brief explanation>"
}}"""


_ANSWER_RELEVANCE_PROMPT = """\
You are a RAG evaluation assistant. Your task is to measure Answer Relevance.

Definition: Answer Relevance measures how directly and completely the generated
answer addresses the user's question. It does NOT check factual correctness —
only whether the answer is on-topic and responsive to what was asked.

Question:
{question}

Generated Answer:
{answer}

Instructions:
- Score 1.0 if the answer directly and completely addresses the question.
- Score 0.5 if the answer partially addresses the question or goes off-topic.
- Score 0.0 if the answer is completely irrelevant or refuses to answer without reason.
- Round the score to 2 decimal places.
- Provide a brief reasoning (1-2 sentences).

Respond with ONLY valid JSON in this exact format:
{{
  "score": <float between 0.0 and 1.0>,
  "reasoning": "<brief explanation>"
}}"""


# ── Individual metric evaluators ──────────────────────────────────────────────

def _extract_json(text: str) -> dict:
    """Extract JSON from LLM response, handling markdown code fences."""
    text = text.strip()
    if text.startswith("```"):
        # Strip ```json ... ``` fences
        lines = text.splitlines()
        text = "\n".join(lines[1:-1]) if len(lines) > 2 else text
    return json.loads(text)


async def _evaluate_context_precision(
    question: str,
    context_chunks: List[str],
    llm,
) -> Dict[str, Any]:
    """Score: what fraction of retrieved chunks are relevant to the question."""
    try:
        context_str = "\n---\n".join(
            f"[Chunk {i+1}]: {chunk}" for i, chunk in enumerate(context_chunks)
        )
        prompt_text = _CONTEXT_PRECISION_PROMPT.format(
            question=question,
            context=context_str,
        )
        from langchain_core.messages import HumanMessage
        response = await llm.ainvoke([HumanMessage(content=prompt_text)])
        data = _extract_json(response.content)
        return {
            "score": float(data.get("score", 0.0)),
            "relevant_chunks": data.get("relevant_chunks"),
            "total_chunks": data.get("total_chunks"),
            "reasoning": data.get("reasoning", ""),
        }
    except Exception as e:
        logger.warning(f"[RAG Eval] context_precision failed: {e}")
        return {"score": None, "reasoning": f"Evaluation failed: {str(e)}"}


async def _evaluate_context_recall(
    question: str,
    answer: str,
    context_chunks: List[str],
    llm,
) -> Dict[str, Any]:
    """Score: how completely does the context cover the answer's claims."""
    try:
        context_str = "\n---\n".join(context_chunks)
        prompt_text = _CONTEXT_RECALL_PROMPT.format(
            question=question,
            answer=answer,
            context=context_str,
        )
        from langchain_core.messages import HumanMessage
        response = await llm.ainvoke([HumanMessage(content=prompt_text)])
        data = _extract_json(response.content)
        return {
            "score": float(data.get("score", 0.0)),
            "supported_claims": data.get("supported_claims"),
            "total_claims": data.get("total_claims"),
            "reasoning": data.get("reasoning", ""),
        }
    except Exception as e:
        logger.warning(f"[RAG Eval] context_recall failed: {e}")
        return {"score": None, "reasoning": f"Evaluation failed: {str(e)}"}


async def _evaluate_answer_relevance(
    question: str,
    answer: str,
    llm,
) -> Dict[str, Any]:
    """Score: how well does the answer address the question."""
    try:
        prompt_text = _ANSWER_RELEVANCE_PROMPT.format(
            question=question,
            answer=answer,
        )
        from langchain_core.messages import HumanMessage
        response = await llm.ainvoke([HumanMessage(content=prompt_text)])
        data = _extract_json(response.content)
        return {
            "score": float(data.get("score", 0.0)),
            "reasoning": data.get("reasoning", ""),
        }
    except Exception as e:
        logger.warning(f"[RAG Eval] answer_relevance failed: {e}")
        return {"score": None, "reasoning": f"Evaluation failed: {str(e)}"}


# ── Public entry point ────────────────────────────────────────────────────────

async def evaluate_rag_response(
    question: str,
    answer: str,
    context_chunks: List[str],
) -> Dict[str, Any]:
    """
    Run all three RAG metrics concurrently and return a structured evaluation dict.

    Args:
        question:       The user's original question.
        answer:         The LLM-generated answer.
        context_chunks: List of raw chunk texts that were passed to the LLM.

    Returns:
        {
          "context_precision": {"score": 0.75, "relevant_chunks": 6,
                                "total_chunks": 8, "reasoning": "..."},
          "context_recall":    {"score": 0.90, "supported_claims": 9,
                                "total_claims": 10, "reasoning": "..."},
          "answer_relevance":  {"score": 1.0,  "reasoning": "..."},
          "overall_score":     0.88   # simple average of the three scores
        }
    """
    if not context_chunks or not answer.strip():
        return {
            "context_precision": {"score": None, "reasoning": "No context available"},
            "context_recall":    {"score": None, "reasoning": "No context available"},
            "answer_relevance":  {"score": None, "reasoning": "No answer available"},
            "overall_score":     None,
        }

    from app.rag.embeddings import get_llm
    llm = get_llm()

    # Run all three evaluations concurrently
    precision_task  = _evaluate_context_precision(question, context_chunks, llm)
    recall_task     = _evaluate_context_recall(question, answer, context_chunks, llm)
    relevance_task  = _evaluate_answer_relevance(question, answer, llm)

    precision, recall, relevance = await asyncio.gather(
        precision_task, recall_task, relevance_task,
        return_exceptions=False,
    )

    # Compute overall score as simple average of available numeric scores
    scores = [
        m["score"] for m in [precision, recall, relevance]
        if m.get("score") is not None
    ]
    overall = round(sum(scores) / len(scores), 3) if scores else None

    return {
        "context_precision": precision,
        "context_recall":    recall,
        "answer_relevance":  relevance,
        "overall_score":     overall,
    }

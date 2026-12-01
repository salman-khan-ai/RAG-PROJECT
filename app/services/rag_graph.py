
from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from sqlalchemy.orm import Session

from app.core.config import get_settings

from app.services.retrieval_service import (
    retrieve_candidate_chunks,
)

from app.services.reranker_service import rerank_chunks
from app.services.context_builder import build_context
from app.services.groq_service import generate_answer


class RAGState(TypedDict):

    question: str
    candidates: list[dict]
    chunks: list[dict]
    answer: str


def build_rag_graph(
    db: Session,
    owner_id: int,
    document_id: int | None = None,
):

    settings = get_settings()

    def retrieve_node(state: RAGState) -> dict:

        candidates = retrieve_candidate_chunks(
            question=state["question"],
            owner_id=owner_id,
            db=db,
            candidate_k=settings.rag_candidate_k,
            document_id=document_id,
        )

        return {
            "candidates": candidates,
        }

    def rerank_node(state: RAGState) -> dict:

        chunks = rerank_chunks(
            question=state["question"],
            candidates=state["candidates"],
            top_k=settings.rag_final_k,
            min_relevance_score=(
                settings.rag_min_relevance_score
            ),
        )

        return {
            "chunks": chunks,
        }

    def generate_node(state: RAGState) -> dict:

        chunks = state["chunks"]

        if not chunks:

            return {
                "answer": (
                    "I don't know based on the provided documents."
                )
            }

        context = build_context(
            chunks=chunks,
            max_characters=settings.max_context_characters,
        )

        answer = generate_answer(
            question=state["question"],
            context=context,
        )

        return {
            "answer": answer,
        }

    workflow = StateGraph(RAGState)

    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("rerank", rerank_node)
    workflow.add_node("generate", generate_node)

    workflow.add_edge(START, "retrieve")
    workflow.add_edge("retrieve", "rerank")
    workflow.add_edge("rerank", "generate")
    workflow.add_edge("generate", END)

    return workflow.compile()

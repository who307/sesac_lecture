"""모드와 오류 처리는 공통 코드, 실제 응답은 RAG 또는 선택 대화 기능으로 연결합니다."""
import os

from dotenv import load_dotenv
from fastapi import HTTPException
from langsmith import tracing_context
from openai import APIError

from .schemas import AskResponse


def answer_question(question: str, conversation_id: str | None = None) -> AskResponse:
    load_dotenv()
    mode = os.getenv("AI_MODE", "mock").strip().lower()
    if mode == "mock":
        return AskResponse(
            answer=f"[모의 응답] '{question}' 질문이 FastAPI까지 전달되었습니다. 실제 LLM은 호출하지 않았습니다.",
            mode="mock",
        )
    if mode != "live":
        raise HTTPException(status_code=503, detail="AI_MODE는 mock 또는 live로 설정하세요.")
    if not os.getenv("OPENAI_API_KEY", "").strip():
        raise HTTPException(status_code=503, detail="AI 서버에 OPENAI_API_KEY 설정이 필요합니다.")
    try:
        with tracing_context(enabled=False):
            if conversation_id is None:
                from .rag_service import answer_with_rag
                content = answer_with_rag(question)
            else:
                from .conversation_support import answer_with_memory
                content = answer_with_memory(question, conversation_id)
    except APIError:
        raise HTTPException(
            status_code=503,
            detail="현재 모델 응답을 받을 수 없습니다. 서버의 키·한도·연결 상태를 확인하세요.",
        ) from None
    if not isinstance(content, str) or not content.strip():
        raise HTTPException(status_code=502, detail="모델에서 유효한 답변을 받지 못했습니다.")
    return AskResponse(answer=content.strip(), mode="live")

from fastapi import FastAPI

from .llm_support import answer_question
from .schemas import AskRequest, AskResponse

app = FastAPI(title="Spring RAG Bridge")

@app.post("/api/v1/ai/answers", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    return answer_question(request.question)





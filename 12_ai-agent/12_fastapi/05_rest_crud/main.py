from typing import Literal
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="PUT과 PATCH")

# 응답으로 돌려줄 할 일의 모양
class TaskResponse(BaseModel):
    id: int
    title: str
    description: str | None
    priority: Literal["low", "normal", "high"]
    completed: bool

# PUT 요청에서 받을(사용할) 값
class TaskReplace(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=300)
    priority: Literal["low", "normal", "high"]
    completed: bool

# PATCH 요청에서 받을(사용할) 값
class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1,  max_length=100)
    description: str | None = Field(default=None, max_length=300)
    priority: Literal["low", "normal", "high"] | None = None
    completed: bool | None = None

tasks: dict[int, TaskResponse] = {
    1: TaskResponse(
        id=1,
        title="FastAPI 문서열기",
        description="/docs에서 endpoint 확인",
        priority="high",
        completed=False
    ),
    2: TaskResponse(
        id=2,
        title="Path와 Query복습",
        description=None,
        priority="normal",
        completed=True
    ),
}

def find_task(task_id: int) -> TaskResponse:
    task = tasks.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="해당 task를 찾을 수 없습니다")
    return task

@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: int) -> TaskResponse:
    return find_task(task_id)

@app.put("/tasks/{task_id}", response_model=TaskResponse)
def replace_task(task_id: int, request: TaskReplace):
    """PUT은 ID를 유지하면서 나머지 자원 표현 전체를 교체"""
    find_task(task_id)
    # 기존 ID에 요청 전체 값을 펼쳐 새 객체를 만들고 해당 항목을 교체한다
    replaced = TaskResponse(id=task_id, **request.model_dump())
    tasks[task_id] = replaced
    return replaced

@app.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, request: TaskUpdate):
    task = find_task(task_id)
    # 보내지 않은 필드는 제외, 명시적으로 보낸 null은 따로 검사
    changed_fields = request.model_dump(exclude_unset=True)
    for field in ("title", "priority", "completed"):
        if field in changed_fields and changed_fields[field] is None: 
            raise HTTPException(status_code=422, detail=f"{field}에는 null을 보낼 수 없습니다.")
    # 기존 값에 보낸 필드(changed_fields)만 덮어쓴 새 객체를 만든다    
    updated = task.model_copy(update=changed_fields)

    tasks[task_id] = updated
    return updated


    
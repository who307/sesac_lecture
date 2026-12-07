from typing import Annotated
from fastapi import FastAPI, Path, Query
from pydantic import BaseModel

app = FastAPI(title="Request Parameters")

class ItemResponse(BaseModel):
    id: int
    name: str
    category: str

ITEMS = [
    ItemResponse(id=1, name="FastAPI 기초", category="python"),
    ItemResponse(id=2, name="REST API", category="web"),
    ItemResponse(id=3, name="Spring 연동", category="java"),
    ItemResponse(id=4, name="파일 API", category="python"),
]

@app.get("/items/{item_id}")
# 경로 값을 정수로 변환하고 1 이상인지 검사한 뒤 함수에 전달한다
def read_item(item_id: Annotated[int, Path(ge=1, description="1 이상의 item ID")]):
    return {"item_id": item_id}

@app.get("/items", response_model=list[ItemResponse])
def list_items(
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=10)] = 3,
    category: str | None = None
):
    # 카테고리가 없으면 전체를, 있으면 해당 카테고리만 남긴다
    filtered = [item for item in ITEMS if category is None or item.category == category]

    return filtered[skip : skip + limit]

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="Request Body")

class ItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    description: str | None = None
    price: float = Field(gt=0)
    tax: float | None = Field(default=None, ge=0)

@app.put("/items/{item_id}")
def update_item(
    item_id: int, 
    item: ItemCreate, 
    notify: bool = False):
    return {"item_id": item_id, "item": item, "notify": notify}
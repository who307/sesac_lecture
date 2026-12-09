from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Response and Errors")

users: dict[int, dict] = {
    1: {
        "id": 1,
        "username": "teacher",
        "password": "password",
        "display_name": "판다"
    }
}

# 응답에 공개할 필드만 정의
class UserResponse(BaseModel):
    id: int
    username: str
    display_name: str

@app.get("/unsafe-user")
def unsafe_user():
    return users[1]

@app.get("/safe-user", response_model=UserResponse)
def safe_user():
    return users[1]

def find_user(user_id: int):
    user = users.get(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다.")
    return user

@app.get("/users/{user_id}", response_model=UserResponse)
def get_user(user_id: int):
    return find_user(user_id)
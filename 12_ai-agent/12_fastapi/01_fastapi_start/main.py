from fastapi import FastAPI, Query

app = FastAPI(title="FastAPI Start")

@app.get("/", tags=["start"])
def root():
    return {"message": "Hello FastAPI"}


# URL의 {name}부분을 함수의 name 매개변수로 받는다
@app.get("/hello/{name}", tags=["start"])
def say_hello(name: str):
    # 파이썬 딕셔너리를 반환하면 FastAPI가 자동으로 JSON으로 변환
    return {"message": f"Hello {name}"}
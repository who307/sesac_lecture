"""Tool 계약의 업무 함수, 검색 데이터와 출력 준비 코드입니다."""
import json

from langchain_core.tools import BaseTool
from pydantic import ValidationError

def calculate_day_budget(
    travelers: int, 
    ticket_price: int,  
    meal_budget: int  
) -> int:
    if travelers < 1:
        raise ValueError("여행 인원은 1명 이상이어야 합니다.")
    if ticket_price < 0 or meal_budget < 0:
        raise ValueError("입장료와 식비는 0원 이상이어야 합니다.")
    return travelers * (ticket_price + meal_budget)

def find_destination(condition: str) -> str:
    """요청 조건에 맞는 여행지를 검색"""
    knowledge = {
        "실내": "롯데월드 아쿠아리움, 서울스카이",
        "무료": "석촌호수, 올림픽공원",
        "산책": "석촌호수, 올림픽공원"
    }
    matches = [
        value for key, value in knowledge.items() if key in condition or condition in key
    ]
    return "\n".join(matches) if matches else "검색 결과 없음"

def describe_tool(selected_tool: BaseTool) -> None:
    """모델에게 전달되는 Tool계약의 세 요소를 출력"""
    print(f"\nTool 이름: {selected_tool.name}")
    print("Tool 설명: ", selected_tool.description)
    print("입력 JSON Schema: ")
    print(
        json.dumps(
            selected_tool.args_schema.model_json_schema(),
            ensure_ascii=False,
            indent=2
        )
    )

def print_schema_error(
    selected_tool: BaseTool, label: str, arguments: dict,
) -> None:
    """잘못된 Tool인자를 실행하고 Schema오류의 핵심만 출력"""
    try:
        selected_tool.invoke(arguments)
    except ValidationError as error:
        first_error = error.errors()[0]
        print(f"{label}: ValidationError")
        print("     오류 위치: ", " -> ".join(str(item) for item in first_error["loc"]))
        print("     오류 종류: ", first_error["type"])
        print("     오류 설명: ", first_error["msg"])

def run_contract_demo(
    estimate_day_budget: BaseTool, search_destination: BaseTool,
) -> None:
    print("[1. 일반 함수와 Tool객체 비교]")
    print("일반 함수 타입: ", type(calculate_day_budget).__name__)
    print("일반 함수에 args_schema가 있는가? ", hasattr(calculate_day_budget, "args_schema"))
    print("Tool 객체 타입: ", type(estimate_day_budget).__name__)
    print("Tool객체에 args_schema가 있는가? ", hasattr(estimate_day_budget, "args_schema"))

    print("\n[2. 모델에게 제공되는 Tool 계약]")
    for selected_tool in (estimate_day_budget, search_destination):
        describe_tool(selected_tool)

    print("\n[3. 정상 실행]")
    budget = estimate_day_budget.invoke(
        {"travelers": 3, "ticket_price": 35000, "meal_budget": 20000}
    )
    print("예산 계산: ", f"{budget:,}원")
    print("장소 검색: ", search_destination.invoke({"condition": "실내"}))

    print("검색 결과 없음:", search_destination.invoke({"condition": "야간 천문대"}))

    print("\n[4. Schema 검증 실패: 함수 실행 전]")
    print_schema_error(
        estimate_day_budget,
        "필수 인자 누락",
        {"travelers": 3, "ticket_price": 35000}
    )

    print("\n[5. 업무 규칙 검증 실패: 함수 내부]")
    try:
        estimate_day_budget.invoke(
            {"travelers": 0, "ticket_price": 35000, "meal_budget": 20000}
        )
    except ValueError as error:
        print(type(error).__name__ + ":", error)

    print("\n[6. 정상 입력 재확인]")
    print("예산 계산:", estimate_day_budget.invoke(
        {"travelers": 3, "ticket_price": 35000, "meal_budget": 20000}
    ))

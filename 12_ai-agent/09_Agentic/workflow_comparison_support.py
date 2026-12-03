"""Workflow/Agent 비교에 사용할 도구, 입력 데이터와 출력 준비 코드입니다."""
import re
from dataclasses import dataclass

from langchain_core.tools import tool

QUESTIONS = [
    ("장소", "비 오는 날 갈 실내 장소를 찾아줘"),
    ("예산", "3명이 입장료 35000원, 식비 20000원씩 쓰면 얼마야?"),
    ("도구 없음", "즐거운 여행이 되라고 인사해줘"),
    (
        "복합 요청",
        "실내 장소를 찾고, 3명이 입장료 35000원과 "
        "식비 20000원씩 쓰는 예산도 계산해줘"
    )
]

@tool
def search_destination(condition: str) -> str:
    """여행 데이터에서 요청 조건에 맞는 장소를 검색"""
    if "실내" in condition:
        return (
            "롯데월드 아쿠아리움: 실내, 입장료 35,000원\n"
            "서울스카이: 실내, 입장료 31,000원"
        )
    if "무료" in condition or "산책" in condition:
        return "석촌호수: 야외 산책, 무료"
    return "검색 결과 없음"

@tool
def estimate_day_budget(request: str)-> str:
    """하루 예산을 계산"""
    values = re.findall(r"[+-]?\d+(?:,\d+)*", request)
    if len(values) < 3:
        return "계산에 필요한 인원, 입장료, 식비가 부족합니다."
    budget_values = values[:3]
    if any(not re.fullmatch(r"[+-]?(?:\d+|\d{1,3}(?:,\d{3})+)", value) for value in budget_values):
        return "숫자 표기를 확인해 주세요. 예: 35000원 또는 35,000원."

    travelers, ticket_price, meal_budget = (int(value.replace(",", "")) for value in budget_values)
    if travelers < 1 or ticket_price < 0 or meal_budget < 0:
        return "여행 인원은 1명 이상, 입장료와 식비는 0원 이상이어야 합니다."
    total = travelers * (ticket_price + meal_budget)
    return f"{travelers}명 하루 예산 비용: {total:,}원"

@dataclass
class workflowResult:
    """개발자가 미리 정의한 workflow 실행 기록"""
    path: list[str]
    observations: list[str]
    answer: str

def write_answer(observations: list[str]) -> str:
    """도구 결과를 간단한 안내문으로 정리합니다. LLM 호출은 없습니다."""
    return "\n".join(observations) if observations else "즐거운 여행 되세요!"

def run_comparison(run_workflow) -> None:
    """같은 질문을 실행하고 도구 선택 근거를 출력합니다."""
    for label, question in QUESTIONS:
        workflow = run_workflow(question)
        print(f"\n{'=' * 80}")
        print(f"[{label}] {question}")
        print("\nWorkflow 결정 주체: 개발자")
        print("Workflow path:", " -> ".join(workflow.path))
        for observation in workflow.observations:
            print("workflow 결과:", observation)

        print("Workflow 최종 답변:", workflow.answer)

    print("\nAgent의 실제 도구 요청은 03_create_agent.py에서 확인합니다.")
    print(f"\n{'=' * 80}")

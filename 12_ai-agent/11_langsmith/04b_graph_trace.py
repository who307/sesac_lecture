import argparse

from typing import NotRequired, TypedDict

from langchain_core.tracers.langchain import wait_for_all_tracers
from langgraph.graph import END, START, StateGraph

from lesson_support import lesson_trace


class BudgetState(TypedDict):
    people: int
    budget: int
    estimated_cost: NotRequired[int]
    passed: NotRequired[bool]


def executor(state: BudgetState) -> dict:
    # 1인 식비 2만 원과 교통비 5천 원을 합산한다.
    return {"estimated_cost": state["people"] * 25_000}


def validator(state: BudgetState) -> dict:
    return {"passed": state["estimated_cost"] <= state["budget"]}


def run_graph(inputs: dict) -> dict:
    builder = StateGraph(BudgetState)
    builder.add_node("executor", executor)
    builder.add_node("validator", validator)
    builder.add_edge(START, "executor")
    builder.add_edge("executor", "validator")
    builder.add_edge("validator", END)
    result = builder.compile().invoke(inputs, config={"run_name": "lesson-budget-graph"})
    wait_for_all_tracers()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LangGraph 노드별 입력과 출력 확인")
    parser.add_argument("--run", action="store_true", help="LangSmith에 실행 기록을 전송합니다.")
    args = parser.parse_args()
    inputs = {"people": 3, "budget": 200_000}
    # --run을 붙였을 때만 아래 실행의 기록을 LangSmith로 보냅니다.
    with lesson_trace(args.run):
        result = run_graph(inputs)
    print(f"예상 비용: {result['estimated_cost']:,}원 / 예산 통과: {result['passed']}")

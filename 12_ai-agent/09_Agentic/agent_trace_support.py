"""Tool Calling 사례와 출력 형식을 제공하는 준비 코드입니다."""
import os

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.graph.state import CompiledStateGraph

from agent_tools import estimate_day_budget, search_destination

DEMO_CASES = [
    (
        "장소 Tool",
        "비 오는 날 갈 실내 장소를 찾아줘",
        ("search_destination",),
    ),
    (
        "예산 Tool",
        "3명이 입장료 35000원, 식비 20000원씩 쓰면 얼마야?",
        ("estimate_day_budget",),
    ),
    (
        "Tool 없음",
        "즐거운 여행이 되라고 인사해줘",
        (),
    ),
    (
        "복수 Tool",
        "실내 장소를 찾고, 3명이 입장료 35000원과 "
        "식비 20000원씩 쓰는 예산도 계산해줘",
        ("search_destination", "estimate_day_budget"),
    ),
]

def build_agent():
    """같은 Tool 계약을 실제 OpenAI 모델에 제공하는 Agent 생성"""
    load_dotenv()
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit(".env에 OPENAI_API_KEY를 설정하세요.")

    model = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    return create_agent(
        model=model,
        tools=[estimate_day_budget, search_destination],
        system_prompt=(
            "너는 여행 도우미다. 필요한 경우에만 Tool을 사용한다. "
            "복합 요청에는 필요한 Tool을 모두 사용한다."
            "Tool 실행 결과를 근거로 최종 답변한다."
        )

    )

def print_message_trace(messages: list) -> None:
    """질문/Action/Observation 해석"""
    print("\n[실제 메시지 추적]")
    for index, message in enumerate(messages, start=1):
        if isinstance(message, HumanMessage):
            print(f"{index}. HumanMessage - 사용자 질문")
            print("     content: ", message.content)
            continue

        if isinstance(message, ToolMessage):
            print(f"{index}. ToolMessage - Observation")
            print("     Tool 이름: ", message.name)
            print("     tool_call_id:", message.tool_call_id)
            print("     실행 결과: ", message.content)
            continue

        if isinstance(message, AIMessage) and message.tool_calls:
            print(f"{index}. AIMessage - Action")
            for tool_call in message.tool_calls:
                print("     Tool 이름: ", tool_call["name"])
                print("     인자:", tool_call["args"])
                print("     tool_call_id:", tool_call["id"])
            continue

        if isinstance(message, AIMessage):
            print(f"{index}. AIMessage - Final Answer")
            print("     content: ", message.content)
            continue
        print(f"{index}. {type(message).__name__}: {message.content}")

def compare_expected_tools(expected: tuple[str, ...], actual: list[str]) -> None:
    """Tool 호출 순서보다 필요한 Tool이 모두 사용됐는지 비교"""
    expected_set = set(expected)
    actual_set = set(actual)
    passed = expected_set == actual_set

    print("\n[예측 검증]")
    print("예상 Tool:", list(expected) if expected else "없음")
    print("실제 Tool:", actual if actual else "없음")
    print("결과:", "PASS" if passed else "CHECK")
    if len(actual) != len(actual_set):
        print("관찰:", "같은 Tool이 두번 이상 호출됐습니다.")



def run_agent_cases(
    agent: CompiledStateGraph, extract_names, *, all_cases: bool = False,
) -> None:
    cases = DEMO_CASES if all_cases else DEMO_CASES[1:2]
    for label, question, expected_tools in cases:
        print(f"\n{'=' * 80}")
        print(f"[샘플: {label}]")
        print("질문: ", question)

        result = agent.invoke(
            {"messages": [{"role": "user", "content": question}]},
            config={"recursion_limit": 12},
        )
        messages = result["messages"]
        print_message_trace(messages)
        compare_expected_tools(expected_tools, extract_names(messages))

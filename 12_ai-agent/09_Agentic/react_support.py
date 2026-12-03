"""검색 데이터, 메시지 출력과 실행 사례를 제공하는 준비 코드입니다."""
from typing import TYPE_CHECKING, Literal

from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from agent_tools import estimate_day_budget

if TYPE_CHECKING:
    from langgraph.graph.state import CompiledStateGraph

RECOVERY_QUESTION = "조용하고 자연을 느낄 수 있는 실내 장소를 찾아줘."
CLARIFICATION_QUESTION = "3명 여행 예산을 계산해줘"

class DestinationSearchInput(BaseModel):
    condition: str = Field(description="사용자가 원하는 여행 장소 조건")
    search_mode: Literal["strict", "broad"] = Field(
        description=(
            "첫 검색은 strict, strict 결과가 NOT_FOUND이면 핵심 조건으로 broad재검색"
        )
    )

@tool(args_schema=DestinationSearchInput)
def destination_lookup(
    condition: str,
    search_mode: Literal["strict", "broad"]
) -> str:
    """송파 장소를 검색합니다. 실패 시 결과의 retry_hint를 참고해서 재검색하세요."""
    exact_data = {
        "실내": "롯데월드 아쿠아리움, 서울스카이",
        "무료 산책": "석촌호수, 올림픽공원",
        "전망": "서울스카이"
    }

    if search_mode == "strict":
        exact_match = exact_data.get(condition.strip())
        if exact_match:
            return f"FOUND | mode=strict | places={exact_match}"
        return (
            "NOT_FOUND | mode=strict | reason=모든 조건의 정확한 일치 결과 없음 | "
            "retry_hint=핵심 조건 하나로 broad 재검색"
        )
    broad_matches = [
        places for keyword, places in exact_data.items()
        if any(word in condition for word in keyword.split())
    ]
    if broad_matches:
        unique_places = list(dict.fromkeys(broad_matches))
        return f"FOUND | mode=broad | places={', '.join(unique_places)}"
    return (
        "NOT_FOUND | mode=broad | reason=핵심 조건으로도 결과 없음 | "
        "retry_hint=사용자에게 조건 변경 요청"
    )

SYSTEM_PROMPT = (
    "너는 여행 도우미다. 다음 규칙을 지켜라.\n"
    "1. 장소 검색의 첫 호출은 사용자의 조건 전체를 condition에 넣고 "
    "search_mode='strict'를 사용한다.\n"
    "2. strict Observation이 NOT_FOUND이면 retry_hint를 읽고 핵심 "
    "조건 하나로 search_mode='broad'를 한 번 호출한다.\n"
    "3. broad도 NOT_FOUND이면 더 호출하지 말고 사용자에게 조건 변경을 요청한다.\n"
    "4. 예산 계산에 인원, 입장료, 식비 중 하나라도 없으면 값을 "
    "추측하거나 Tool을 호출하지 말고 사용자에게 질문한다.\n"
    "5. FOUND Observation을 받은 뒤에만 장소를 추천한다."
)

def print_react_trace(messages: list) -> None:
    """외부에서 관찰 가능한 Action과 Observation만 순서대로 출력합니다."""
    print("\n[ReAct 실행 추적]")
    action_number = 0
    observation_number = 0

    for message in messages:
        if isinstance(message, AIMessage) and message.tool_calls:
            for tool_call in message.tool_calls:
                action_number += 1
                print(f"Action {action_number}")
                print("  Tool:", tool_call["name"])
                print("  인자:", tool_call["args"])
                print("  tool_call_id:", tool_call["id"])
            continue

        if isinstance(message, ToolMessage):
            observation_number += 1
            print(f"Observation {observation_number}")
            print("  Tool:", message.name)
            print("  결과:", message.content)
            print("  tool_call_id:", message.tool_call_id)
            continue

        if isinstance(message, AIMessage):
            print("Final Answer")
            print("  내용:", message.content)

def analyze_recovery(messages: list) -> None:
    """검색 호출 ID와 결과를 맞춰 strict 실패 후 broad 성공을 확인합니다."""
    calls = [
        call
        for message in messages
        if isinstance(message, AIMessage)
        for call in message.tool_calls
        if call["name"] == "destination_lookup"
    ]
    results_by_id = {
        message.tool_call_id: str(message.content)
        for message in messages
        if isinstance(message, ToolMessage)
    }
    search_modes = [call["args"].get("search_mode", "없음") for call in calls]
    result_codes = [
        results_by_id.get(call["id"], "결과 없음").split("|", 1)[0].strip()
        for call in calls
    ]
    passed = (
        search_modes == ["strict", "broad"]
        and result_codes == ["NOT_FOUND", "FOUND"]
    )
    print("\n[회복 검증]")
    print("검색 mode 변화:", search_modes)
    print("호출별 결과:", result_codes)
    print("결과:", "PASS" if passed else "CHECK")

def analyze_clarification(messages: list) -> None:
    """정보가 부족한 질문에서 Tool을 호출하지 않았는지 검증합니다."""
    tool_calls = [
        tool_call
        for message in messages
        if isinstance(message, AIMessage)
        for tool_call in message.tool_calls
    ]
    print("\n[추가 질문 검증]")
    print("Tool 호출 수:", len(tool_calls))
    print("결과:", "PASS" if not tool_calls else "CHECK")
    print("확인:", "최종 답변이 입장료와 식비를 다시 질문하는지 읽어보세요.")

def run_case(graph: "CompiledStateGraph", label: str, question: str) -> list:
    print(f"\n{'=' * 80}")
    print(f"[사례: {label}]")
    print("질문: ", question)
    result = graph.invoke(
        {"messages": [{"role": "user", "content": question}]},
        config={"recursion_limit": 10}
    )
    messages = result["messages"]
    print_react_trace(messages)
    return messages



def run_react_demo(graph) -> None:
    recovery_messages = run_case(graph, "검색 실패 후 회복", RECOVERY_QUESTION)
    analyze_recovery(recovery_messages)
    clarification_messages = run_case(graph, "계산 정보 부족", CLARIFICATION_QUESTION)
    analyze_clarification(clarification_messages)

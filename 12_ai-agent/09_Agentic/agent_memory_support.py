"""추천 데이터와 메시지 검증·출력을 제공하는 준비 코드입니다."""
from typing import TYPE_CHECKING

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from langgraph.graph.state import CompiledStateGraph

PROFILE_MESSAGE = "내 이름은 수진이고 아이와 여행해. 전체 예산은 20만원이야."
RECOMMENDATION_QUESTION = "내 조건에 맞는 장소를 추천해줘."
BUDGET_UPDATE = "전체 예산을 15만원으로 변경해줘"

class RecommendationInput(BaseModel):
    traveler_name: str = Field(description="이전 대화에서 확인한 여행자 이름")
    companion: str = Field(description="이전 대화에서 확인한 동행인")
    max_budget: int = Field(description="이전 대화에서 확인한 전체 예산 상한(원)")

@tool(args_schema=RecommendationInput)
def recommend_destination(
    traveler_name: str,
    companion: str,
    max_budget: int
) -> str:
    """여행자 이름, 동행인, 전체예산이 모두 있을 때 송파 장소를 추천합니다."""
    # 실제 서비스라면 VectorStore나 외부 장소 API를 호출할 자리
    options = [
        ("롯데월드 아쿠아리움", 180000, "아이와 함께 방문하기 좋은 실내 장소"),
        ("송파책박물관", 120000, "아이와 함께 둘러볼 수 있는 실내 장소"),
        ("석촌호수", 50000, "가볍게 산책할 수 있는 야외 장소")
    ]
    affordable = [
        f"{name}: 수업용 예상 비용 {cost:,}원, {reason}"
        for name, cost, reason in options
        if cost <= max_budget
    ]
    if not affordable:
        return f"{traveler_name}님의 예산 {max_budget:,}원 이하 추천 결과가 없습니다."
    return (
        f"{traveler_name}님과 {companion}조건의 추천 결과\n"
        + "\n".join(affordable)
    )

SYSTEM_PROMPT = (
    "너는 여행 도우미다. 다음 규칙을 지켜라.\n"
    "1. 사용자가 장소 추천을 요청할 때만 recommend_destination을 호출한다.\n"
    "2. 현재 Thread의 대화에서 가장 최근 이름, 동행인, 전체 예산을 찾는다.\n"
    "3. 세 정보가 모두 있을 때만 Tool을 호출한다.\n"
    "4. 정보가 하나라도 없으면 값을 추측하지 말고 사용자에게 질문한다.\n"
    "5. 사용자가 정보를 수정하면 가장 최근 값을 사용한다."
)

def extract_tool_calls(messages: list) -> list[dict]:
    """이번 Turn에서 모델이 만든 Tool Call을 모두 추출합니다."""
    return [
        tool_call
        for message in messages
        if isinstance(message, AIMessage)
        for tool_call in message.tool_calls
    ]

def final_answer(messages: list) -> str:
    """이번 Turn의 마지막 AIMessage 내용을 반환합니다."""
    for message in reversed(messages):
        if isinstance(message, AIMessage) and not message.tool_calls:
            return str(message.content)
    return "최종 AIMessage 없음"

# 누적 기록에서 마지막 사용자 질문 이후만 골라 도구 인자·실행 결과·답변을 출력한다.
def print_latest_turn(messages: list) -> None:
    """관찰할 범위만 고른다. 저장 기록과 모델에 전달할 메시지는 변경하지 않는다."""
    latest_turn = []
    for message in reversed(messages):
        latest_turn.append(message)
        if isinstance(message, HumanMessage):
            break
    latest_turn.reverse()

    calls = extract_tool_calls(latest_turn)
    if not calls:
        print("도구 요청: 없음")
    for call in calls:
        print("요청한 도구:", call["name"])
        print("요청 인자:", call["args"])
        for message in latest_turn:
            if isinstance(message, ToolMessage) and message.tool_call_id == call["id"]:
                print("도구 실행 결과:", message.content)
    print("Agent 답변:", final_answer(latest_turn))


def verify_no_tool(label: str, messages: list) -> None:
    """정보 저장·수정·부족 Turn에서 Tool 미호출을 확인합니다."""
    calls = extract_tool_calls(messages)
    print(f"\n[{label}]")
    print("Tool 호출 수:", len(calls))
    print("결과:", "PASS" if not calls else "CHECK")
    print("Agent 답변:", final_answer(messages))

def verify_recommendation_call(
    label: str, messages: list, expected_budget: int,
) -> None:
    """이번 호출의 인자와 호출 ID에 연결된 실행 결과를 함께 확인합니다."""
    calls = extract_tool_calls(messages)
    recommendation_calls = [
        call for call in calls if call["name"] == "recommend_destination"
    ]
    print(f"\n[{label}]")
    print("Tool 호출 수:", len(calls))
    if not recommendation_calls:
        print("Tool Call: 없음")
        print("전체 결과: CHECK")
        print("Agent 답변:", final_answer(messages))
        return

    call = recommendation_calls[-1]
    arguments = call["args"]
    results = [
        message for message in messages
        if isinstance(message, ToolMessage) and message.tool_call_id == call["id"]
    ]
    name_ok = arguments.get("traveler_name") == "수진"
    companion_ok = "아이" in str(arguments.get("companion", ""))
    budget_ok = arguments.get("max_budget") == expected_budget
    execution_ok = len(results) == 1 and results[0].status == "success"
    single_call = len(calls) == 1
    print("Tool:", call["name"])
    print("Tool 인자:", arguments)
    print("tool_call_id:", call["id"])
    print("Tool 실행 결과:", results[0].content if results else "대응 결과 없음")
    print("이름 기억:", "PASS" if name_ok else "CHECK")
    print("동행인 기억:", "PASS" if companion_ok else "CHECK")
    print("예산 기억:", "PASS" if budget_ok else "CHECK")
    print(
        "전체 결과:",
        "PASS" if all((name_ok, companion_ok, budget_ok, execution_ok, single_call)) else "CHECK",
    )
    print("Agent 답변:", final_answer(messages))

def print_checkpoint_evidence(
    agent: "CompiledStateGraph", label: str, config: dict,
) -> None:
    """Thread별 실제 Checkpoint 메시지 수와 사용자 메시지를 출력합니다."""
    state = agent.get_state(config)
    messages = list(state.values.get("messages", []))
    human_messages = [
        str(message.content)
        for message in messages
        if isinstance(message, HumanMessage)
    ]

    print(f"\n[Checkpoint: {label}]")
    print("State keys:", list(state.values.keys()))
    print("저장 메시지 수:", len(messages))
    print("저장 사용자 메시지:")
    for content in human_messages:
        print("-", content)
    print("구조화된 profile 필드가 있는가?:", "profile" in state.values)



def run_memory_demo(agent, make_config, run_turn) -> None:
    same_thread = make_config("student-1")
    different_thread = make_config("student-2")

    profile_turn = run_turn(agent, same_thread, PROFILE_MESSAGE)
    verify_no_tool("1. 같은 Thread에 여행 조건 저장", profile_turn)

    first_recommendation = run_turn(agent, same_thread, RECOMMENDATION_QUESTION)
    verify_recommendation_call(
        "2. 이전 대화로 Tool 인자 생성", first_recommendation, expected_budget=200000,
    )

    update_turn = run_turn(agent, same_thread, BUDGET_UPDATE)
    verify_no_tool("3. 같은 Thread에서 예산 수정", update_turn)

    update_recommendation = run_turn(agent, same_thread, RECOMMENDATION_QUESTION)
    verify_recommendation_call(
        "4. 수정된 예산으로 Tool 인자 생성", update_recommendation, expected_budget=150000,
    )

    isolated_recommendation = run_turn(agent, different_thread, RECOMMENDATION_QUESTION)
    verify_no_tool("5. 다른 Thread 격리", isolated_recommendation)
    print("확인:", "이름·동행인·예산을 다시 묻는지 최종 답변을 읽으세요.")

    print_checkpoint_evidence(agent, "student-1", same_thread)
    print_checkpoint_evidence(agent, "student-2", different_thread)

import os
import re
from typing import Literal

from dotenv import load_dotenv
from langsmith import traceable

from provided_workflow.travel_domain import (
    TripRequest,
    calculate_budget_options,
    compose_draft,
    search_destinations,
    validate_draft,
)


LANGSMITH_REQUIRED = (
    "LANGSMITH_API_KEY",
    "LANGSMITH_LESSON_ALIAS",
)


def lesson_project_name() -> str:
    return f"travel-workflow-{os.getenv('LANGSMITH_LESSON_ALIAS', '').strip()}"


def langsmith_setting_errors() -> list[str]:
    """LangSmith 업로드에 필요한 설정의 누락과 잘못된 값을 찾습니다."""
    load_dotenv()
    errors = [
        f"{name} 누락"
        for name in LANGSMITH_REQUIRED
        if not os.getenv(name, "").strip()
    ]
    alias = os.getenv("LANGSMITH_LESSON_ALIAS", "").strip()
    if alias and not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,31}", alias):
        errors.append("수업 별칭은 소문자·숫자·하이픈으로 최대 32자까지 입력하세요.")

    api_key = os.getenv("LANGSMITH_API_KEY", "").strip().lower()
    if api_key.startswith(("your_", "여기에", "본인의")):
        errors.append("LANGSMITH_API_KEY를 실제 Key로 변경하세요.")
    return errors


def require_langsmith_settings() -> None:
    """잘못된 LangSmith 설정을 실제 업로드 전에 친절하게 차단합니다."""
    errors = langsmith_setting_errors()
    if errors:
        raise SystemExit("LangSmith 설정 오류: " + " / ".join(errors))


@traceable(name="d-travel-workflow")
def run_workflow(
    inputs: dict, version: Literal["baseline", "fixed", "runtime_error"] = "fixed"
) -> dict:
    request = TripRequest(**inputs)

    # 수정 전에는 장소 검색을 건너뛰어서 비용 계산에 빈 후보 목록이 들어간다.
    places = [] if version == "baseline" else search_destinations(request)
    budget_options = calculate_budget_options(request, places)

    # 예외 실습에서는 초안 작성이 빠져 검증 전에 실행이 끝난다.
    if version == "runtime_error":
        raise ValueError("실행 결과에 Draft가 없습니다. compose Task를 확인하세요.")

    draft = compose_draft(request, places, budget_options)
    report = validate_draft(request, draft, budget_options)
    return {"draft": draft.model_dump(), "validation": report.model_dump()}


def baseline_target(inputs: dict) -> dict:
    """장소 검색을 건너뛴 결과를 반환합니다."""
    return run_workflow(
        inputs,
        version="baseline",
        langsmith_extra={
            "metadata": {"workflow_version": "baseline"},
            "tags": ["travel-workflow", "baseline"],
        },
    )


def fixed_target(inputs: dict) -> dict:
    """장소 검색을 포함한 결과를 반환합니다."""
    return run_workflow(
        inputs,
        version="fixed",
        langsmith_extra={
            "metadata": {"workflow_version": "fixed"},
            "tags": ["travel-workflow", "fixed"],
        },
    )


# 입력과 기대 기준을 짝지어 둔다. 예산이 부족한 세 번째 사례는 거절이 정답이다.
EVALUATION_CASES = [
    {
        "inputs": {
            "goal": "비 오는 날 아이와 갈 송파 하루 일정을 만들어줘.",
            "weather": "rain",
            "people": 3,
            "budget": 200_000,
            "children": True,
        },
        "outputs": {"expected_pass": True},
    },
    {
        "inputs": {
            "goal": "맑은 날 2명이 갈 송파 하루 일정을 만들어줘.",
            "weather": "clear",
            "people": 2,
            "budget": 100_000,
            "children": False,
        },
        "outputs": {"expected_pass": True},
    },
    {
        "inputs": {
            "goal": "비 오는 날 3명이 5만원으로 갈 일정을 만들어줘.",
            "weather": "rain",
            "people": 3,
            "budget": 50_000,
            "children": True,
        },
        "outputs": {
            "expected_pass": False,
            "expected_failure_keyword": "예산 50,000원을 초과",
        },
    },
]


def workflow_evaluator(outputs: dict, reference_outputs: dict) -> dict:
    """PASS/FAIL뿐 아니라 실패 이유가 기대 조건과 같은지도 평가합니다."""
    # Workflow의 실제 검증 결과와 Dataset에 적어 둔 기대 결과를 나누어 읽는다.
    actual_pass = bool(outputs["validation"]["passed"])
    expected_pass = bool(reference_outputs["expected_pass"])
    selected_place = outputs["draft"]["selected_place"]
    failures = list(outputs["validation"]["failed_conditions"])
    # 예산 부족으로 거절한 것과 Task를 빠뜨려 실패한 것을 구분한다.
    has_missing_task = any(
        "Task의 실행 결과가 없습니다." in failure for failure in failures
    )
    passed = actual_pass == expected_pass
    # 성공해야 하는 사례는 장소가 선택되고 실패 이유도 없어야 정답이다.
    if expected_pass:
        passed = passed and selected_place is not None and not failures
    else:
        # 실패해야 하는 사례는 기대한 이유로 거절해야 정답이다. Task 누락은 정답이 아니다.
        expected_failure = reference_outputs.get("expected_failure_keyword", "")
        passed = passed and bool(expected_failure) and any(
            expected_failure in failure for failure in failures
        ) and not has_missing_task
    return {
        "key": "workflow_requirement_match",
        # Workflow의 성공 여부가 아니라, 기대 기준과 일치하면 1점이다.
        "score": int(passed),
        "comment": (
            f"expected_pass={expected_pass}, actual_pass={actual_pass}, "
            f"selected_place={selected_place}, failures={failures}"
        ),
    }

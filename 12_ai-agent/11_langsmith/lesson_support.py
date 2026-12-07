"""실행 옵션, 공통 입력, Dataset 준비와 출력은 준비 코드로 제공합니다."""
import json
import os
from contextlib import contextmanager

from langsmith import Client, tracing_context

from workflow_components import (
    EVALUATION_CASES, lesson_project_name, require_langsmith_settings,
    run_workflow, workflow_evaluator,
)

DEMO_INPUTS = {
    "goal": "비 오는 날 아이와 갈 송파 하루 일정을 만들어줘.",
    "weather": "rain",
    "people": 3,
    "budget": 200_000,
    "children": True,
}
BASELINE_EXPERIMENT_PREFIX = "workflow-baseline"
FIXED_EXPERIMENT_PREFIX = "workflow-fixed"


def lesson_dataset_name() -> str:
    return f"workflow-v1-{os.getenv('LANGSMITH_LESSON_ALIAS', '').strip()}"


@contextmanager
def lesson_trace(upload: bool):
    """블록 안의 실행을 필요할 때만 기록하고, 종료 전에 전송을 기다립니다."""
    client = None
    if upload:
        require_langsmith_settings()
        client = Client()

    project = lesson_project_name() if upload else None
    try:
        with tracing_context(enabled=upload, client=client, project_name=project):
            yield
    finally:
        if client is not None:
            client.flush()
            print("Trace 전송 대기를 마쳤습니다. 수신 여부는 LangSmith 화면에서 확인하세요.")


def show_local_scores() -> None:
    with tracing_context(enabled=False):
        for version in ("baseline", "fixed"):
            scores = []
            for case in EVALUATION_CASES:
                result = run_workflow(case["inputs"], version=version)
                scores.append(workflow_evaluator(result, case["outputs"])["score"])
            print(f"[로컬 평가] {version}: {scores}")


def case_signature(inputs: dict, outputs: dict) -> str:
    return json.dumps({"inputs": inputs, "outputs": outputs}, sort_keys=True, ensure_ascii=False)


def require_lesson_dataset(client: Client) -> None:
    dataset = lesson_dataset_name()
    if not client.has_dataset(dataset_name=dataset):
        raise SystemExit("Dataset이 없습니다. 05_dataset_evaluation.py --create-dataset을 먼저 실행하세요.")
    actual = [
        case_signature(example.inputs, example.outputs or {})
        for example in client.list_examples(dataset_name=dataset)
    ]
    expected = [case_signature(case["inputs"], case["outputs"]) for case in EVALUATION_CASES]
    if sorted(actual) != sorted(expected):
        raise SystemExit(
            "기존 Dataset의 사례가 수업 데이터와 다릅니다. "
            "새 수업 별칭(LANGSMITH_LESSON_ALIAS)을 정한 뒤 --create-dataset을 실행하세요."
        )


def ensure_dataset(client: Client) -> None:
    # .env의 별칭으로 Dataset 이름을 정합니다.
    dataset = lesson_dataset_name()
    # 같은 이름의 Dataset이 없으면 빈 Dataset부터 만듭니다.
    if not client.has_dataset(dataset_name=dataset):
        client.create_dataset(dataset_name=dataset, description="여행 Workflow 평가용 세 사례")
    examples = list(client.list_examples(dataset_name=dataset))
    # 비어 있을 때만 사례를 추가
    if not examples:
        client.create_examples(dataset_name=dataset, examples=EVALUATION_CASES)
    # 저장된 입력과 기대값을 EVALUATION_CASES와 비교합니다.
    require_lesson_dataset(client)
    print(f"Dataset 준비 확인: {dataset} (3개 사례)")


def experiment_names(client: Client, prefix: str) -> list[str]:
    return [
        project.name
        for project in client.list_projects(
            name_contains=prefix,
            reference_dataset_name=lesson_dataset_name(),
            limit=10,
        )
        if project.name == prefix or project.name.startswith(f"{prefix}-")
    ]

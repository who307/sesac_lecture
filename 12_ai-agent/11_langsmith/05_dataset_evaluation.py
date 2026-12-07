import argparse

from langsmith import Client

from lesson_support import (
    BASELINE_EXPERIMENT_PREFIX, ensure_dataset,
    experiment_names, lesson_dataset_name, show_local_scores,
)
from workflow_components import baseline_target, require_langsmith_settings, workflow_evaluator


def main() -> None:
    parser = argparse.ArgumentParser(description="평가 Dataset과 수정 전 실험 준비")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--create-dataset", action="store_true", help="세 평가 사례를 LangSmith에 저장합니다.")
    mode.add_argument("--evaluate-baseline", action="store_true", help="수정 전 버전을 평가합니다.")
    parser.add_argument("--new-experiment", action="store_true", help="기존 실험이 있어도 새 실험을 만듭니다.")
    args = parser.parse_args()
    if args.new_experiment and not args.evaluate_baseline:
        parser.error("--new-experiment는 --evaluate-baseline과 함께 사용합니다.")
    if not (args.create_dataset or args.evaluate_baseline):
        show_local_scores()
        print("[LOCAL] 서버 작업 없음. --create-dataset 또는 --evaluate-baseline으로 서버 작업을 선택하세요.")
        return
    require_langsmith_settings()
    client = Client()
    if args.create_dataset:
        ensure_dataset(client)
        return

    existing = experiment_names(client, BASELINE_EXPERIMENT_PREFIX)
    if existing and not args.new_experiment:
        print("기존 baseline 실험을 먼저 확인하세요:", existing)
        return
    client.evaluate(
        baseline_target,  # 수정 전 코드 실행
        data=lesson_dataset_name(),  # 입력과 기대값이 담긴 Dataset 이름
        evaluators=[workflow_evaluator],  # 실제 결과와 기대값을 비교하는 채점 함수
        experiment_prefix=BASELINE_EXPERIMENT_PREFIX,  # 실험 이름 앞부분: workflow-baseline
        max_concurrency=1,  # 사례를 한 번에 하나씩 처리
        upload_results=True,  # 실제 결과와 점수를 LangSmith에 저장
        metadata={"version": "baseline", "lesson": "workflow-evaluation"},  # 실험에 남길 버전과 용도
    )
    print("baseline 평가를 마쳤습니다. 서버 화면에서 세 사례의 점수와 오류를 확인하세요.")


if __name__ == "__main__":
    main()

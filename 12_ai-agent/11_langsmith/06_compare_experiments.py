import argparse

from langsmith import Client

from lesson_support import (
    BASELINE_EXPERIMENT_PREFIX, FIXED_EXPERIMENT_PREFIX,
    experiment_names, lesson_dataset_name,
)
from workflow_components import fixed_target, require_langsmith_settings, workflow_evaluator


def main() -> None:
    parser = argparse.ArgumentParser(description="같은 Dataset에서 수정 후 버전 평가")
    parser.add_argument("--run", action="store_true", help="수정 후 버전을 평가합니다.")
    parser.add_argument("--new-experiment", action="store_true", help="기존 실험이 있어도 새 실험을 만듭니다.")
    args = parser.parse_args()
    if args.new_experiment and not args.run:
        parser.error("--new-experiment는 --run과 함께 사용합니다.")
    if not args.run:
        print("[LOCAL] 서버 작업 없음. 실제 fixed 평가: python D_11_Langsmith/06_compare_experiments.py --run")
        return
    require_langsmith_settings()
    print("Dataset:", lesson_dataset_name())
    client = Client()
    baselines = experiment_names(client, BASELINE_EXPERIMENT_PREFIX)
    if not baselines:
        raise SystemExit("baseline 실험이 없습니다. 05_dataset_evaluation.py --evaluate-baseline을 먼저 실행하세요.")
    fixed = experiment_names(client, FIXED_EXPERIMENT_PREFIX)
    if fixed and not args.new_experiment:
        print("기존 fixed 실험을 먼저 확인하세요:", fixed)
        return
    client.evaluate(
        fixed_target,  # 수정 후 코드 실행
        data=lesson_dataset_name(),  # 입력과 기대값이 담긴 Dataset 이름
        evaluators=[workflow_evaluator],  # 실제 결과와 기대값을 비교하는 채점 함수
        experiment_prefix=FIXED_EXPERIMENT_PREFIX,  # 실험 이름 앞부분: workflow-fixed
        max_concurrency=1,  # 사례를 한 번에 하나씩 처리
        upload_results=True,  # 실제 결과와 점수를 LangSmith에 저장
        metadata={"version": "fixed", "lesson": "workflow-evaluation"},  # 실험에 남길 버전과 용도
    )
    print("baseline 후보:", baselines)
    print("Datasets & Experiments에서 같은 Dataset의 baseline·fixed를 선택해 사례별 점수를 비교하세요.")


if __name__ == "__main__":
    main()

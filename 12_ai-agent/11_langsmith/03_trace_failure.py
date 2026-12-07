import argparse

from lesson_support import DEMO_INPUTS, lesson_trace
from workflow_components import run_workflow


def main() -> None:
    parser = argparse.ArgumentParser(description="검증 실패와 실행 예외 구분")
    parser.add_argument("--run", action="store_true", help="LangSmith에 실행 기록을 전송합니다.")
    parser.add_argument("--runtime-error", action="store_true", help="초안 작성 직전에 일부러 예외를 발생시킵니다.")
    args = parser.parse_args()
    version = "baseline"
    if args.runtime_error:
        version = "runtime_error"

    # --run을 붙였을 때만 아래 실행의 기록을 LangSmith로 보냅니다.
    with lesson_trace(args.run):
        result = run_workflow(DEMO_INPUTS, version=version)

    print("Draft:", result["draft"])
    print("Validation:", result["validation"])


if __name__ == "__main__":
    main()

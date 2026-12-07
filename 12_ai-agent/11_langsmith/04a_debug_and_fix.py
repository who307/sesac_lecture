import argparse

from lesson_support import DEMO_INPUTS, lesson_trace
from workflow_components import run_workflow


def main() -> None:
    parser = argparse.ArgumentParser(description="장소 검색을 추가한 흐름 확인")
    parser.add_argument("--run", action="store_true", help="LangSmith에 실행 기록을 전송합니다.")
    args = parser.parse_args()
    # --run을 붙였을 때만 아래 실행의 기록을 LangSmith로 보냅니다.
    with lesson_trace(args.run):
        result = run_workflow(DEMO_INPUTS, version="fixed")

    print("Draft:", result["draft"])
    print("Validation:", result["validation"])


if __name__ == "__main__":
    main()

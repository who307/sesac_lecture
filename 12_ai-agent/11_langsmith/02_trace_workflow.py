import argparse
import os

from dotenv import load_dotenv
from langsmith import Client, traceable, tracing_context

@traceable
def search_destination(weather: str) -> str:
    if weather == "비":
        return "서울책보고"
    return "석촌호수"

@traceable
def plan_trip(weather: str) -> str:
    place = search_destination(weather)
    return f"오늘은 {place}에 가보세요."


def main() -> None:
    # --run을 붙이면 args.run은 True, 생략하면 False가 된다.
    parser = argparse.ArgumentParser(description="여행 일정 함수의 실행 기록 확인")
    parser.add_argument("--run", action="store_true", help="LangSmith에 실행 기록을 전송합니다.")
    args = parser.parse_args()

    # 기본 실행은 추적을 끄고 결과를 출력한 뒤 종료한다.
    if not args.run:
        with tracing_context(enabled=False):
            print(plan_trip("비"))
        return

    # 기록을 보낼 때만 .env에서 API 키와 프로젝트 별칭을 읽는다.
    load_dotenv()
    api_key = os.getenv("LANGSMITH_API_KEY", "").strip()
    alias = os.getenv("LANGSMITH_LESSON_ALIAS", "").strip()
    if not api_key or not alias:
        raise SystemExit(".env에 LANGSMITH_API_KEY와 LANGSMITH_LESSON_ALIAS를 설정하세요.")

    # API 키로 LangSmith에 연결할 객체를 만들고, 별칭으로 프로젝트 이름을 정한다.
    client = Client(api_key=api_key)
    project = f"travel-workflow-{alias}"
    # 이 블록 안에서 호출한 일정 함수와 장소 검색 함수의 실행을 기록한다.
    with tracing_context(enabled=True, client=client, project_name=project):
        print(plan_trip("비"))
    # 종료하기 전에 전송 대기 중인 기록을 보내는 작업이 끝날 때까지 기다린다.
    client.flush()


if __name__ == "__main__":
    main()

"""환경 확인은 준비된 코드에서 시작합니다. 기본 실행은 로컬 확인입니다."""
import argparse
import os

from langsmith import Client

from workflow_components import LANGSMITH_REQUIRED, langsmith_setting_errors, lesson_project_name


def masked(value: str | None) -> str:
    return "SET" if value and value.strip() else "MISSING"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true", help="인증된 프로젝트 조회로 연결을 확인합니다.")
    args = parser.parse_args()
    errors = langsmith_setting_errors()
    print("[환경 변수]")
    for name in LANGSMITH_REQUIRED:
        value = os.getenv(name)
        print(f"{name}: {masked(value) if name == 'LANGSMITH_API_KEY' else value or 'MISSING'}")
    if errors:
        for error in errors:
            print("-", error)
        if args.run:
            raise SystemExit("설정을 수정한 뒤 다시 실행하세요.")
        return
    print("Trace 프로젝트:", lesson_project_name())
    if not args.run:
        print("[DRY RUN] 실제 인증 연결 확인: python D_11_Langsmith/01_setup_check.py --run")
        return
    try:
        list(Client().list_projects(limit=1))
    except Exception as error:
        raise SystemExit(f"LangSmith 인증/연결 확인 실패 ({type(error).__name__}). 키·워크스페이스·연결 주소를 확인하세요.") from None
    print("LangSmith 인증된 프로젝트 조회: OK (Trace 업로드 확인과는 별개입니다.)")


if __name__ == "__main__":
    main()

from typing import Literal

from langsmith import traceable
from pydantic import BaseModel, Field

class TripRequest(BaseModel):
    """여행 조사 Node들이 공통으로 읽는 사용자 요구사항입니다."""

    weather: Literal["rain", "clear"] = "rain"
    people: int = Field(default=3, ge=1, le=10)
    budget: int = Field(default=200_000, ge=10_000)
    children: bool = True


class Place(BaseModel):
    """필터링과 비용 계산에 필요한 최소 장소 데이터입니다."""

    name: str
    indoor: bool
    child_friendly: bool
    admission_per_person: int


class ItineraryDraft(BaseModel):
    """Executor가 조사 결과로 만든 검증 가능한 일정 초안입니다."""

    selected_place: str | None
    indoor: bool
    child_friendly: bool
    estimated_cost: int = Field(ge=0)
    summary: str


class ValidationReport(BaseModel):
    """Validator가 완료 기준과 Draft를 비교한 결과입니다."""

    passed: bool
    failed_conditions: list[str]


PLACES = [
    Place(
        name="롯데월드 아쿠아리움",
        indoor=True,
        child_friendly=True,
        admission_per_person=35_000,
    ),
    Place(
        name="서울스카이",
        indoor=True,
        child_friendly=True,
        admission_per_person=31_000,
    ),
    Place(
        name="서울책보고",
        indoor=True,
        child_friendly=True,
        admission_per_person=0,
    ),
    Place(
        name="석촌호수",
        indoor=False,
        child_friendly=True,
        admission_per_person=0,
    ),
    Place(
        name="올림픽공원",
        indoor=False,
        child_friendly=True,
        admission_per_person=0,
    ),
]


@traceable(name="task-destination", run_type="tool")
def search_destinations(request: TripRequest) -> list[Place]:
    """날씨와 아이 동반 조건으로 실제 장소 목록을 필터링합니다.

    비가 오면 실내 장소만 남기고, children이 True면 아이 친화 장소만
    남깁니다. 따라서 요청값을 바꾸면 결과 개수와 장소가 달라집니다.
    """
    candidates = PLACES
    if request.weather == "rain":
        candidates = [place for place in candidates if place.indoor]
    if request.children:
        candidates = [place for place in candidates if place.child_friendly]
    return candidates


@traceable(name="task-budget", run_type="tool")
def calculate_budget_options(
    request: TripRequest,
    places: list[Place],
) -> list[dict[str, int | str | bool]]:
    """후보 장소마다 인원수 기반 예상 총비용과 예산 충족 여부를 계산합니다.

    총비용은 입장료와 수업용 식비·교통비 추정치의 합계입니다. 실제 가격으로
    오해하지 않도록 각 결과에 estimate라는 성격을 유지합니다.
    """
    meal = 20_000 * request.people
    transport = 5_000 * request.people
    options = []
    for place in places:
        admission = place.admission_per_person * request.people
        total = admission + meal + transport
        options.append(
            {
                "place": place.name,
                "admission": admission,
                "meal": meal,
                "transport": transport,
                "total": total,
                "within_budget": total <= request.budget,
            }
        )
    return options


@traceable(name="task-compose", run_type="tool")
def compose_draft(
    request: TripRequest,
    places: list[Place],
    budget_options: list[dict[str, int | str | bool]],
) -> ItineraryDraft:
    """예산을 충족하는 후보 중 가장 저렴한 장소로 일정 초안을 만듭니다.

    만족하는 후보가 없으면 장소를 임의로 고르지 않고 selected_place=None으로
    남깁니다. 이 값은 Validator가 실패 원인을 명확하게 판단하게 합니다.
    """
    affordable = [
        option for option in budget_options if bool(option["within_budget"])
    ]
    if not affordable:
        return ItineraryDraft(
            selected_place=None,
            indoor=False,
            child_friendly=False,
            estimated_cost=0,
            summary="현재 조건과 예산을 모두 만족하는 장소를 선택하지 못했습니다.",
        )

    selected = min(affordable, key=lambda option: int(option["total"]))
    place = next(place for place in places if place.name == selected["place"])
    return ItineraryDraft(
        selected_place=place.name,
        indoor=place.indoor,
        child_friendly=place.child_friendly,
        estimated_cost=int(selected["total"]),
        summary=(
            f"선택 장소는 {place.name}입니다. "
            f"{request.people}명 예상 비용은 {int(selected['total']):,}원입니다."
        ),
    )


@traceable(name="validator")
def validate_draft(
    request: TripRequest,
    draft: ItineraryDraft,
    budget_options: list[dict[str, int | str | bool]],
) -> ValidationReport:
    """Draft를 장소 존재, 날씨, 아이 동반, 예산 기준으로 검증합니다."""
    failures = []
    if not budget_options:
        failures.append("budget Task의 실행 결과가 없습니다.")
    if draft.selected_place is None:
        failures.append("조건을 만족하는 장소가 선택되지 않았습니다.")
    if request.weather == "rain" and not draft.indoor:
        failures.append("비 오는 날에는 실내 장소가 필요합니다.")
    if request.children and not draft.child_friendly:
        failures.append("아이 동반 가능 장소가 필요합니다.")
    if draft.estimated_cost > request.budget:
        failures.append(
            f"예상 비용 {draft.estimated_cost:,}원이 예산 {request.budget:,}원을 초과합니다."
        )
    if budget_options and not any(option["within_budget"] for option in budget_options):
        cheapest = min(int(option["total"]) for option in budget_options)
        failures.append(f"최저 예상 비용 {cheapest:,}원이 예산 {request.budget:,}원을 초과합니다.")
    return ValidationReport(
        passed=not failures,
        failed_conditions=failures,
    )

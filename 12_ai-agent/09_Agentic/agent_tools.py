"""앞에서 작성한 Tool 계약을 재사용하는 준비 코드입니다."""
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from tool_contract_support import (
    calculate_day_budget,
    find_destination,
)

class BudgetInput(BaseModel):
    """예산 계산 Tool의 입력 계약입니다."""
    travelers: int = Field(description="여행 인원수")
    ticket_price: int = Field(description="1인 기준 입장료(원)")
    meal_budget: int = Field(description="1인 기준 식비(원)")


@tool(args_schema=BudgetInput)
def estimate_day_budget(
    travelers: int,
    ticket_price: int,
    meal_budget: int,
) -> int:
    """인원수와 1인 비용을 사용해 여행자의 하루 전체 예산을 계산"""
    return calculate_day_budget(travelers, ticket_price, meal_budget)


class DestinationInput(BaseModel):
    condition: str = Field(min_length=1, description="원하는 장소 조건: 실내, 무료 또는 산책")


@tool(args_schema=DestinationInput)
def search_destination(condition: str) -> str:
    """요청 조건에 맞는 여행지를 검색"""
    return find_destination(condition)

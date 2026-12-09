from typing import Literal

from pydantic import BaseModel, Field, field_validator


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)

    @field_validator("question")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("질문은 공백일 수 없습니다.")
        return value.strip()


class AskResponse(BaseModel):
    answer: str
    mode: Literal["mock", "live"]

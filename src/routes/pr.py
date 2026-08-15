from pydantic import BaseModel, ValidationError, Field, field_validator
from fastapi import APIRouter, Depends, HTTPException
import os

from dotenv import load_dotenv
from src.llm.schema import Schema, BlastRadius, Confidence

load_dotenv()

router = APIRouter()

class PRRiskInput(BaseModel):
    input: str = Field(min_length=3, max_length=200000)
    @field_validator("input")
    @classmethod
    def input_not_empty(cls, v):
        if not v.strip():
            raise ValueError("Input is required")
        return v.strip()


def call_llm(diff: str) -> Schema:
    """Call the LLM to get a risk assessment for the given diff"""

    if os.getenv("LLM_STUB") == "1":
        return Schema(
            blast_radius=BlastRadius.medium,
            reasons=["stubbed response, LLM_STUB=1, no live call made"],
            suggested_reviewers=["stub-team"],
            confidence=Confidence.medium,
        )
    raise NotImplementedError("LLM call not implemented")        


@router.post("/pr-risk", response_model=Schema)
def pr_risk(payload: PRRiskInput):
    """Endpoint to get PR risk"""

    try:
        return call_llm(payload.input)
    except Exception as e:
        raise HTTPException(status_code=501, detail=str(e))
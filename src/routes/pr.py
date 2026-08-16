from pydantic import BaseModel, ValidationError, Field, field_validator
from fastapi import APIRouter, Depends, HTTPException
from dotenv import load_dotenv
# from src.llm.schema import Schema, BlastRadius, Confidence
from pathlib import Path

import json
import os
import openai

router = APIRouter()
load_dotenv()

client = openai.OpenAI(
    base_url= os.getenv("LLM_BASE_URL"),
    api_key= os.getenv("LLM_API_KEY"),
)


class PRRiskInput(BaseModel):
    input: str = Field(min_length=3, max_length=200000)
    @field_validator("input")
    @classmethod
    def input_not_empty(cls, v):
        if not v.strip():
            raise ValueError("Input is required")
        return v.strip()

def load_system_prompt() -> str:
    project_root = Path(__file__).resolve().parents[2]
    return (project_root / "prompts" / "job-v1.md").read_text()


def call_llm(diff: str) -> str:
    """Call the LLM to get a risk assessment for the given diff"""

    
    # if os.getenv("LLM_STUB") == "1":
    #     return Schema(
    #         blast_radius=BlastRadius.medium,
    #         reasons=["stubbed response, LLM_STUB=1, no live call made"],
    #         suggested_reviewers=["stub-team"],
    #         confidence=Confidence.medium,
    #     )

    response = client.chat.completions.create(
        model=os.getenv("LLM_MODEL"),
        temperature=0.2,
        messages=[
            {
                "role": "system",
                "content": load_system_prompt(),
            },
            {
                "role": "user",
                "content": json.dumps({"diff": diff}),
            },
        ],
    )
    return response.choices[0].message.content


@router.post("/pr-risk")
def pr_risk(payload: PRRiskInput):
    """Endpoint to get PR risk"""
    print("pr_risk route hit", flush=True)

    try:
        return call_llm(payload.input)
    except openai.APIConnectionError as e:
        print(f"LLM call failed: {e!r}")
        raise HTTPException(status_code=502, detail=f"LLM unreachable: {e}")
    except openai.AuthenticationError as e:
        print(f"LLM call failed: {e!r}")
        raise HTTPException(status_code=502, detail=f"LLM auth failed: {e}")
    except Exception as e:
        print(f"LLM call failed: {e!r}")
        raise HTTPException(status_code=500, detail=str(e))

from pydantic import BaseModel, ValidationError, Field, field_validator
from fastapi import APIRouter, Depends, HTTPException
from dotenv import load_dotenv
from src.llm.schema import model_validation_schema, BlastRadius
from pathlib import Path
from datetime import timezone, datetime

import json
import os
import openai

PROMPT_VERSION = 1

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

class LLMOutputError(Exception):
    """Raised when the LLM output is invalid or unexpected"""
    def __init__(self, raw_output: str, error: str):
        self.raw_output = raw_output,
        self.error = error,
        super().__init__(error)


def load_system_prompt() -> str:
    """Load the system prompt from the prompts/job-v1.md file"""
    project_root = Path(__file__).resolve().parents[2]
    return (project_root / "prompts" / "job-v1.md").read_text()

def strip_fence(text: str) -> str:
    """Strip code fence from the text"""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    return text.strip()

def extract_json_object(text: str) -> str:
    """Extract the JSON object from the text, stripping code fence if present"""
    text = strip_fence(text)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1 or end < start:
        return text
    return text[start:end + 1]

def parse_and_validate(raw: str) -> model_validation_schema:
    return model_validation_schema.model_validate_json(extract_json_object(raw))

def repair_call(diff: str, broken_output: str, error: str) -> str:
    """One retry, give the model its own broken answer and the exact validation error"""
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
           {
             "role": "assistant",
             "content": broken_output,
           },
           {
               "role": "user",
               "content": (
                   f"Your previous answer was rejected for this reason: {error}\n"
                   "Return only corrected JSON matching the schema."
               ),
           }
        ],
    )
    return response.choices[0].message.content

def quarantine(diff: str, raw_output: str, error: str):
    """Quarantine the given diff, raw output, and error by logging them to a file"""
    log_dir = Path(__file__).resolve().parents[2] / "logs"
    log_dir.mkdir(exist_ok=True)
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "prompt_version": PROMPT_VERSION,
        "input": diff,
        "raw_output": raw_output,
        "error": error,
    }
    with open(log_dir / "quarantine.jsonl", "a") as f:
        f.write(json.dumps(entry) + "\n")


def call_llm(diff: str) -> str:
    """Call the LLM to get a risk assessment for the given diff"""
    if os.getenv("LLM_STUB") == "1":
        return model_validation_schema(
            blast_radius=BlastRadius.medium,
            reasons=["stubbed response, LLM_STUB=1, no live call made"],
            suggested_reviewers=["stub-team"],
            confidence=0.5,
        )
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

def get_pr_risk(diff: str) -> model_validation_schema:
    """Get the PR risk by calling the LLM and parsing the response"""
    raw = call_llm(diff)
    try:
        return parse_and_validate(raw)
    except (json.JSONDecodeError, ValidationError) as first_err:
        repaired_raw = repair_call(diff, raw, str(first_err))
        try:
            return parse_and_validate(repaired_raw)
        except (json.JSONDecodeError, ValidationError) as second_err:
            quarantine(diff, repaired_raw, str(second_err))
            raise LLMOutputError(repaired_raw, str(second_err))


@router.post("/pr-risk", response_model=model_validation_schema)
def pr_risk(payload: PRRiskInput):
    """Endpoint to get PR risk"""
    print("pr_risk route hit", flush=True)
    try:
        return get_pr_risk(payload.input)
    except LLMOutputError:
        raise HTTPException(
            status_code=422,
            detail="Model output did not match the required schema after one repair attempt. See logs/quarantine.jsonl.",
        )
    except openai.APIConnectionError as e:
        raise HTTPException(status_code=502, detail=f"LLM unreachable: {e}")
    except openai.AuthenticationError as e:
        raise HTTPException(status_code=502, detail=f"LLM auth failed: {e}")
    except Exception as e:
        print(f"LLM call failed: {e!r}", flush=True)
        raise HTTPException(status_code=500, detail=str(e))

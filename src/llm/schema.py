from pydantic import BaseModel, Field
from enum import Enum

class BlastRadius(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    unknown = "unknown"

class Confidence(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"

class Schema(BaseModel):
    model_config = {"extra": "forbid"}
    
    blast_radius: BlastRadius
    reasons: list[str] = Field(min_length=1)
    suggested_reviewers: list[str]
    confidence: Confidence
"""Pydantic schemas for AI vision product grading."""

from typing import Literal

from pydantic import BaseModel, Field


class Defect(BaseModel):
    """A defect identified during product grading."""

    type: str = Field(..., min_length=1)
    location: str = Field(..., min_length=1)
    severity: Literal["minor", "moderate", "major"]
    description: str = Field(..., min_length=1)


class GradingResult(BaseModel):
    """Result of AI-powered product grading."""

    grade: Literal["A", "B", "C", "D"]
    confidence: float = Field(..., ge=0.0, le=1.0)
    defects: list[Defect] = Field(default_factory=list)
    refurbishment_needed: list[str] = Field(default_factory=list)
    estimated_refurb_cost: int = Field(..., ge=0, description="Refurbishment cost in cents")
    low_confidence_grade: bool = False

"""Pydantic schemas for the Circular Intelligence Engine."""

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ProductCategory(str, Enum):
    """Supported product categories."""

    electronics = "electronics"
    footwear = "footwear"
    clothing = "clothing"
    accessories = "accessories"
    home_appliances = "home_appliances"


class SustainabilityMetrics(BaseModel):
    """Environmental impact metrics for a CIE decision."""

    co2_saved: float = Field(..., ge=0, description="CO2 saved in kg")
    water_saved: float = Field(..., ge=0, description="Water saved in liters")
    waste_diverted: float = Field(..., ge=0, description="Waste diverted in kg")
    circularity_score: int = Field(..., ge=0, le=100)


class CIEInput(BaseModel):
    """Input data for the Circular Intelligence Engine evaluation."""

    grade: Literal["A", "B", "C", "D"]
    confidence: float = Field(..., ge=0.0, le=1.0)
    category: ProductCategory
    original_price: int = Field(..., gt=0, description="Original price in cents")
    estimated_refurb_cost: int = Field(..., ge=0, description="Estimated refurbishment cost in cents")


class CIEDecision(BaseModel):
    """Decision output from the Circular Intelligence Engine."""

    decision: Literal["RESELL", "REFURBISH_RESELL", "DONATE", "RECYCLE"]
    confidence: int = Field(..., ge=0, le=100)
    reasoning: list[str] = Field(..., min_length=1)
    expected_recovery: int = Field(..., ge=0, description="Expected recovery in cents")
    co2_saved: float = Field(..., ge=0, description="CO2 saved in kg")
    sustainability_impact: SustainabilityMetrics

    @field_validator("reasoning")
    @classmethod
    def validate_reasoning_non_empty_strings(cls, v: list[str]) -> list[str]:
        """Ensure each reasoning entry is a non-empty string."""
        for entry in v:
            if not entry.strip():
                raise ValueError("each reasoning entry must be a non-empty string")
        return v

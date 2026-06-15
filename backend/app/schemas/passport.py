"""Pydantic schemas for Product Passport generation."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.cie import SustainabilityMetrics


class PassportEvent(BaseModel):
    """A single event in the product passport timeline."""

    timestamp: str
    event: str
    details: str


class TrustScoreBreakdown(BaseModel):
    """Breakdown of the trust score components."""

    condition_confidence: float = Field(..., ge=0, le=30)
    refurbishment_quality: float = Field(..., ge=0, le=30)
    category_reliability: float = Field(..., ge=0, le=20)
    ai_confidence: float = Field(..., ge=0, le=20)
    total: float = Field(..., ge=0, le=100)

    @model_validator(mode="after")
    def validate_total_equals_sum(self) -> "TrustScoreBreakdown":
        """Ensure total equals the sum of all component scores."""
        computed = (
            self.condition_confidence
            + self.refurbishment_quality
            + self.category_reliability
            + self.ai_confidence
        )
        if abs(self.total - computed) > 0.1:
            raise ValueError(
                f"total ({self.total}) must equal the sum of components ({computed:.1f})"
            )
        return self


class ProductPassport(BaseModel):
    """Complete product passport with trust score and history."""

    id: str
    return_request_id: str
    product_id: str
    trust_score: float = Field(..., ge=0, le=100)
    grade: Literal["A", "B", "C", "D"]
    ai_decision: Literal["RESELL", "REFURBISH_RESELL", "DONATE", "RECYCLE"]
    refurbishment_actions: list[str] = Field(default_factory=list)
    sustainability_impact: SustainabilityMetrics
    timeline: list[PassportEvent] = Field(default_factory=list)
    return_history: list = Field(default_factory=list)
    inspection_history: list = Field(default_factory=list)
    created_at: datetime

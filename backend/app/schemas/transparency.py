"""Pydantic schemas for Transparency Report generation."""

from pydantic import BaseModel, Field

from app.schemas.passport import TrustScoreBreakdown


class VerifiedReason(BaseModel):
    """AI-verified return reason with consistency assessment."""

    original: str
    verified: bool
    ai_assessment: str
    consistency_score: float = Field(..., ge=0, le=100)


class DecisionSupportData(BaseModel):
    """Data to support buyer purchasing decisions."""

    pros: list[str] = Field(default_factory=list)
    cons: list[str] = Field(default_factory=list)
    comparable_new_price: int = Field(..., ge=0, description="Comparable new price in cents")
    savings_percentage: float = Field(..., ge=0, le=100)
    warranty_info: str
    return_policy: str


class TransparencyReport(BaseModel):
    """Full transparency report for buyer trust."""

    id: str
    return_request_id: str
    product_passport_id: str
    return_state_gallery: list[str] = Field(default_factory=list)
    return_reason: VerifiedReason
    grading_summary: str
    decision_explanation: str
    trust_score_explainability: TrustScoreBreakdown
    buyer_decision_support: DecisionSupportData
    generated_at: str
    download_url: str

"""Pydantic schemas for Next Best Owner matching."""

from enum import Enum

from pydantic import BaseModel, Field, model_validator


class MatchSignal(str, Enum):
    """Signals that contributed to a buyer match."""

    budget_based = "budget_based"
    review_oriented = "review_oriented"
    quality_focused = "quality_focused"
    filter_based = "filter_based"
    engagement_based = "engagement_based"
    cart_abandonment_recovery = "cart_abandonment_recovery"
    previously_interested = "previously_interested"


class MatchScoreBreakdown(BaseModel):
    """Breakdown of the match score components."""

    product_similarity: float = Field(..., ge=0, le=30)
    budget_compatibility: float = Field(..., ge=0, le=20)
    wishlist_interest: float = Field(..., ge=0, le=15)
    cart_abandonment: float = Field(..., ge=0, le=10)
    engagement: float = Field(..., ge=0, le=10)
    review_preference: float = Field(..., ge=0, le=10)
    filter_preference: float = Field(..., ge=0, le=5)
    total: float = Field(..., ge=0, le=100)

    @model_validator(mode="after")
    def validate_total_equals_sum(self) -> "MatchScoreBreakdown":
        """Ensure total equals the sum of all component scores."""
        computed = (
            self.product_similarity
            + self.budget_compatibility
            + self.wishlist_interest
            + self.cart_abandonment
            + self.engagement
            + self.review_preference
            + self.filter_preference
        )
        if abs(self.total - computed) > 0.1:
            raise ValueError(
                f"total ({self.total}) must equal the sum of components ({computed:.1f})"
            )
        return self


class BuyerMatch(BaseModel):
    """A matched buyer for a second-life product."""

    customer_id: str
    customer_name: str
    match_score: float = Field(..., ge=0, le=100)
    score_breakdown: MatchScoreBreakdown
    match_signals: list[MatchSignal] = Field(..., min_length=1)
    recommendation: str

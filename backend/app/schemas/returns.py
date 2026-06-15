"""Pydantic schemas for return request/response validation."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class ReturnReasonCategory(str, Enum):
    """Allowed reason categories for a return submission."""

    defective = "defective"
    not_as_described = "not_as_described"
    changed_mind = "changed_mind"
    wrong_item = "wrong_item"
    better_price_found = "better_price_found"
    no_longer_needed = "no_longer_needed"


class ReturnStatus(str, Enum):
    """Status progression for a return request."""

    submitted = "submitted"
    validating_media = "validating_media"
    media_rejected = "media_rejected"
    grading = "grading"
    graded = "graded"
    evaluating = "evaluating"
    evaluated = "evaluated"
    passport_created = "passport_created"
    matched = "matched"
    completed = "completed"


class ReturnSubmissionRequest(BaseModel):
    """Schema for submitting a new return request."""

    product_id: str = Field(..., min_length=1, description="UUID of the product being returned")
    reason: str = Field(..., min_length=50, description="Detailed reason for return (min 50 chars)")
    reason_category: ReturnReasonCategory
    user_id: str = Field(..., min_length=1, description="UUID of the user submitting the return")

    @field_validator("reason")
    @classmethod
    def validate_reason_length(cls, v: str) -> str:
        """Ensure reason has meaningful content (not just whitespace)."""
        if len(v.strip()) < 50:
            raise ValueError("reason must contain at least 50 non-whitespace characters")
        return v


class ReturnResponse(BaseModel):
    """Schema for return request responses."""

    id: str
    product_id: str
    user_id: str
    reason: str
    reason_category: ReturnReasonCategory
    status: ReturnStatus
    media_urls: list[str] = Field(default_factory=list)
    video_url: Optional[str] = None
    quality_score: Optional[int] = Field(default=None, ge=0, le=100)
    created_at: datetime
    updated_at: datetime

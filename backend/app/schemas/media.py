"""Pydantic schemas for media quality validation."""

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class QualityIssueType(str, Enum):
    """Types of quality issues detected in uploaded media."""

    blur = "blur"
    low_lighting = "low_lighting"
    overexposure = "overexposure"
    product_not_visible = "product_not_visible"
    missing_angles = "missing_angles"
    multiple_products = "multiple_products"
    shaky_video = "shaky_video"
    insufficient_duration = "insufficient_duration"


class QualityIssue(BaseModel):
    """A single quality issue found in uploaded media."""

    type: QualityIssueType
    severity: Literal["low", "medium", "high"]
    description: str
    affected_media: str = Field(..., description="Filename or 'video'")


class MediaQualityResult(BaseModel):
    """Result of media quality validation."""

    valid: bool
    quality_score: int = Field(..., ge=0, le=100)
    issues: list[QualityIssue] = Field(default_factory=list)
    required_actions: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_valid_matches_score(self) -> "MediaQualityResult":
        """Ensure valid flag is consistent with quality_score threshold."""
        if self.quality_score >= 70 and not self.valid:
            raise ValueError(
                "valid must be True when quality_score >= 70"
            )
        if self.quality_score < 70 and self.valid:
            raise ValueError(
                "valid must be False when quality_score < 70"
            )
        return self

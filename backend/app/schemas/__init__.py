"""Pydantic schemas for the Second Life Commerce API."""

from app.schemas.cie import (
    CIEDecision,
    CIEInput,
    ProductCategory,
    SustainabilityMetrics,
)
from app.schemas.grading import Defect, GradingResult
from app.schemas.matching import BuyerMatch, MatchScoreBreakdown, MatchSignal
from app.schemas.media import MediaQualityResult, QualityIssue, QualityIssueType
from app.schemas.passport import PassportEvent, ProductPassport, TrustScoreBreakdown
from app.schemas.returns import (
    ReturnReasonCategory,
    ReturnResponse,
    ReturnStatus,
    ReturnSubmissionRequest,
)
from app.schemas.transparency import (
    DecisionSupportData,
    TransparencyReport,
    VerifiedReason,
)

__all__ = [
    # Returns
    "ReturnSubmissionRequest",
    "ReturnResponse",
    "ReturnReasonCategory",
    "ReturnStatus",
    # Media
    "MediaQualityResult",
    "QualityIssue",
    "QualityIssueType",
    # Grading
    "GradingResult",
    "Defect",
    # CIE
    "CIEInput",
    "CIEDecision",
    "SustainabilityMetrics",
    "ProductCategory",
    # Passport
    "ProductPassport",
    "TrustScoreBreakdown",
    "PassportEvent",
    # Matching
    "BuyerMatch",
    "MatchScoreBreakdown",
    "MatchSignal",
    # Transparency
    "TransparencyReport",
    "VerifiedReason",
    "DecisionSupportData",
]

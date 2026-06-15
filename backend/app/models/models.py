"""SQLAlchemy models for the Second Life Commerce system."""

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import relationship, validates

from .base import Base


class User(Base):
    """Customer/buyer profile with behavioral data."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("budget_min >= 0", name="ck_users_budget_min"),
        CheckConstraint("budget_max >= 0", name="ck_users_budget_max"),
        CheckConstraint("budget_max >= budget_min", name="ck_users_budget_range"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    budget_min = Column(Integer, nullable=False)  # cents
    budget_max = Column(Integer, nullable=False)  # cents
    purchase_history = Column(JSON, default=list)
    wishlist = Column(JSON, default=list)
    cart_activity = Column(JSON, default=list)
    browsing_history = Column(JSON, default=list)
    brand_preferences = Column(JSON, default=list)
    category_affinities = Column(JSON, default=dict)
    rating_preferences = Column(JSON, default=dict)
    quality_preferences = Column(JSON, default=list)
    filter_usage_history = Column(JSON, default=list)
    saved_products = Column(JSON, default=list)
    shared_products = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)

    @validates("budget_min", "budget_max")
    def validate_budget(self, key: str, value: int) -> int:
        """Validate that budget values are in cents (non-negative)."""
        if value < 0:
            raise ValueError(f"{key} must be non-negative (value in cents)")
        return value


class Product(Base):
    """Product catalog entry."""

    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("original_price >= 0", name="ck_products_original_price"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    category = Column(String(50), nullable=False)
    brand = Column(String(100), nullable=False)
    original_price = Column(Integer, nullable=False)  # cents
    description = Column(Text)
    specifications = Column(JSON, default=dict)
    image_url = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)

    @validates("original_price")
    def validate_price(self, key: str, value: int) -> int:
        """Validate that price is in cents (non-negative)."""
        if value < 0:
            raise ValueError("original_price must be non-negative (value in cents)")
        return value


class ReturnRequest(Base):
    """A product return request initiated by a customer."""

    __tablename__ = "return_requests"
    __table_args__ = (
        CheckConstraint("length(reason) >= 50", name="ck_return_requests_reason_length"),
        CheckConstraint(
            "status IN ('submitted', 'validating_media', 'media_rejected', 'grading', "
            "'graded', 'evaluating', 'evaluated', 'passport_created', 'matched', 'completed', 'processing_error')",
            name="ck_return_requests_status",
        ),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    reason = Column(Text, nullable=False)  # min 50 chars
    reason_category = Column(String(50), nullable=False)
    status = Column(String(30), default="submitted")
    media_urls = Column(JSON, default=list)
    video_url = Column(String(500))
    quality_score = Column(Float)
    quality_issues = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User")
    product = relationship("Product")

    @validates("reason")
    def validate_reason(self, key: str, value: str) -> str:
        """Validate that reason is at least 50 characters."""
        if len(value) < 50:
            raise ValueError("reason must be at least 50 characters")
        return value


class GradingResult(Base):
    """AI grading result for a returned product."""

    __tablename__ = "grading_results"
    __table_args__ = (
        CheckConstraint("grade IN ('A', 'B', 'C', 'D')", name="ck_grading_results_grade"),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_grading_results_confidence"),
        CheckConstraint("estimated_refurb_cost >= 0", name="ck_grading_results_refurb_cost"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    return_request_id = Column(
        UUID(as_uuid=True), ForeignKey("return_requests.id"), unique=True, nullable=False
    )
    grade = Column(String(1), nullable=False)  # A, B, C, D
    confidence = Column(Float, nullable=False)  # 0.0 - 1.0
    defects = Column(JSON, default=list)
    refurbishment_needed = Column(JSON, default=list)
    estimated_refurb_cost = Column(Integer, default=0)  # cents
    created_at = Column(DateTime, default=datetime.utcnow)

    return_request = relationship("ReturnRequest")

    @validates("grade")
    def validate_grade(self, key: str, value: str) -> str:
        """Validate that grade is one of A, B, C, D."""
        if value not in ("A", "B", "C", "D"):
            raise ValueError("grade must be one of: A, B, C, D")
        return value

    @validates("confidence")
    def validate_confidence(self, key: str, value: float) -> float:
        """Validate that confidence is between 0 and 1."""
        if value < 0 or value > 1:
            raise ValueError("confidence must be between 0 and 1")
        return value


class CIEDecision(Base):
    """Circular Intelligence Engine decision for a return request."""

    __tablename__ = "cie_decisions"
    __table_args__ = (
        CheckConstraint("confidence >= 0 AND confidence <= 100", name="ck_cie_decisions_confidence"),
        CheckConstraint(
            "decision IN ('RESELL', 'REFURBISH_RESELL', 'DONATE', 'RECYCLE')",
            name="ck_cie_decisions_decision",
        ),
        CheckConstraint("expected_recovery >= 0", name="ck_cie_decisions_expected_recovery"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    return_request_id = Column(
        UUID(as_uuid=True), ForeignKey("return_requests.id"), unique=True, nullable=False
    )
    decision = Column(String(20), nullable=False)  # RESELL, REFURBISH_RESELL, DONATE, RECYCLE
    confidence = Column(Integer, nullable=False)  # 0-100
    reasoning = Column(JSON, default=list)
    expected_recovery = Column(Integer, default=0)  # cents
    co2_saved = Column(Float, default=0)  # kg
    sustainability_metrics = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)

    return_request = relationship("ReturnRequest")

    @validates("confidence")
    def validate_confidence(self, key: str, value: int) -> int:
        """Validate that confidence score is between 0 and 100."""
        if value < 0 or value > 100:
            raise ValueError("confidence must be between 0 and 100")
        return value


class ProductPassport(Base):
    """Digital product passport with trust scoring."""

    __tablename__ = "product_passports"
    __table_args__ = (
        CheckConstraint("trust_score >= 0 AND trust_score <= 100", name="ck_product_passports_trust_score"),
        CheckConstraint("grade IN ('A', 'B', 'C', 'D')", name="ck_product_passports_grade"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    return_request_id = Column(
        UUID(as_uuid=True), ForeignKey("return_requests.id"), unique=True, nullable=False
    )
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"))
    trust_score = Column(Float, nullable=False)  # 0-100
    trust_score_breakdown = Column(JSON, default=dict)
    grade = Column(String(1), nullable=False)
    ai_decision = Column(String(20), nullable=False)
    refurbishment_actions = Column(JSON, default=list)
    sustainability_impact = Column(JSON, default=dict)
    timeline = Column(JSON, default=list)
    return_history = Column(JSON, default=list)
    inspection_history = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)

    return_request = relationship("ReturnRequest")
    product = relationship("Product")

    @validates("trust_score")
    def validate_trust_score(self, key: str, value: float) -> float:
        """Validate that trust score is between 0 and 100."""
        if value < 0 or value > 100:
            raise ValueError("trust_score must be between 0 and 100")
        return value

    @validates("grade")
    def validate_grade(self, key: str, value: str) -> str:
        """Validate that grade is one of A, B, C, D."""
        if value not in ("A", "B", "C", "D"):
            raise ValueError("grade must be one of: A, B, C, D")
        return value


class Match(Base):
    """A match between a second-life product and a potential buyer."""

    __tablename__ = "matches"
    __table_args__ = (
        CheckConstraint("match_score >= 0 AND match_score <= 100", name="ck_matches_match_score"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    return_request_id = Column(
        UUID(as_uuid=True), ForeignKey("return_requests.id"), nullable=False
    )
    customer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    match_score = Column(Float, nullable=False)  # 0-100
    score_breakdown = Column(JSON, default=dict)
    match_signals = Column(JSON, default=list)
    recommendation = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    return_request = relationship("ReturnRequest")
    customer = relationship("User")

    @validates("match_score")
    def validate_match_score(self, key: str, value: float) -> float:
        """Validate that match score is between 0 and 100."""
        if value < 0 or value > 100:
            raise ValueError("match_score must be between 0 and 100")
        return value


class TransparencyReport(Base):
    """Buyer-facing transparency report for a second-life product."""

    __tablename__ = "transparency_reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    return_request_id = Column(
        UUID(as_uuid=True), ForeignKey("return_requests.id"), unique=True, nullable=False
    )
    product_passport_id = Column(
        UUID(as_uuid=True), ForeignKey("product_passports.id")
    )
    return_state_gallery = Column(JSON, default=list)
    verified_reason = Column(JSON, default=dict)
    grading_summary = Column(Text)
    decision_explanation = Column(Text)
    trust_explainability = Column(JSON, default=dict)
    buyer_decision_support = Column(JSON, default=dict)
    download_url = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)

    return_request = relationship("ReturnRequest")
    product_passport = relationship("ProductPassport")

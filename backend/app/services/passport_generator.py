"""Product Passport generation and trust scoring service."""

import uuid
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.models import (
    CIEDecision,
    GradingResult,
    Product,
    ProductPassport,
    ReturnRequest,
)
from app.schemas.cie import SustainabilityMetrics
from app.schemas.passport import PassportEvent, TrustScoreBreakdown
from app.schemas.returns import ReturnStatus
from app.services.sustainability import calculate_sustainability


def calculate_trust_score(
    condition_confidence: float,
    refurbishment_quality: float,
    category_reliability: float,
    ai_confidence: float,
) -> TrustScoreBreakdown:
    """Calculate the weighted components of the product trust score.

    Formula:
        Trust = 30% * condition_confidence
              + 30% * refurbishment_quality
              + 20% * category_reliability
              + 20% * ai_confidence
    """
    cond_score = round(condition_confidence * 30.0, 1)
    refurb_score = round(refurbishment_quality * 30.0, 1)
    cat_score = round(category_reliability * 20.0, 1)
    ai_score = round(ai_confidence * 20.0, 1)
    total = round(cond_score + refurb_score + cat_score + ai_score, 1)

    return TrustScoreBreakdown(
        condition_confidence=cond_score,
        refurbishment_quality=refurb_score,
        category_reliability=cat_score,
        ai_confidence=ai_score,
        total=total,
    )


async def generate_passport(
    db: AsyncSession,
    return_request_id: str,
) -> ProductPassport:
    """Generate and store a digital ProductPassport for a processed return request.

    Args:
        db: Async database session.
        return_request_id: UUID string of the return request.

    Returns:
        The created ProductPassport SQLAlchemy model (which matches schema).
    """
    request_uuid = uuid.UUID(return_request_id)

    # 1. Fetch return request, grading result, and CIE decision
    stmt = (
        select(ReturnRequest)
        .options(selectinload(ReturnRequest.product))
        .where(ReturnRequest.id == request_uuid)
    )
    res = await db.execute(stmt)
    return_req = res.scalar_one_or_none()
    if not return_req:
        raise ValueError(f"Return request '{return_request_id}' not found.")

    res_grade = await db.execute(
        select(GradingResult).where(GradingResult.return_request_id == request_uuid)
    )
    grading = res_grade.scalar_one_or_none()
    if not grading:
        raise ValueError(f"Grading result for return '{return_request_id}' not found.")

    res_cie = await db.execute(
        select(CIEDecision).where(CIEDecision.return_request_id == request_uuid)
    )
    cie = res_cie.scalar_one_or_none()
    if not cie:
        raise ValueError(f"CIE decision for return '{return_request_id}' not found.")

    product = return_req.product

    # 2. Calculate Trust Score components
    # Condition confidence is from grading confidence
    cond_conf = grading.confidence

    # Refurbishment quality: 1.0 if no refurbishment is needed,
    # otherwise scales down slightly based on estimated cost relative to product original price
    if not grading.refurbishment_needed:
        refurb_qual = 1.0
    else:
        # Scale cost relative to price (max penalty of 0.3)
        price_ratio = grading.estimated_refurb_cost / product.original_price if product.original_price > 0 else 0.0
        refurb_qual = max(0.7, 1.0 - price_ratio)

    # Category reliability success rate
    cat_reliability_map = {
        "electronics": 0.85,
        "footwear": 0.90,
        "clothing": 0.92,
        "accessories": 0.95,
        "home_appliances": 0.88,
    }
    cat_reliability = cat_reliability_map.get(product.category.lower(), 0.90)

    # AI confidence (combination of grading confidence and decision confidence)
    ai_conf = (grading.confidence + (cie.confidence / 100.0)) / 2.0

    breakdown = calculate_trust_score(
        condition_confidence=cond_conf,
        refurbishment_quality=refurb_qual,
        category_reliability=cat_reliability,
        ai_confidence=ai_conf,
    )

    # 3. Create Timeline Events
    now_str = datetime.utcnow().isoformat() + "Z"
    timeline = [
        PassportEvent(
            timestamp=return_req.created_at.isoformat() + "Z",
            event="Return Request Submitted",
            details=f"Reason: {return_req.reason_category}. Customer description provided.",
        ),
        PassportEvent(
            timestamp=now_str,
            event="Media Quality Verified",
            details=f"Passed with quality score of {return_req.quality_score:.0f}/100.",
        ),
        PassportEvent(
            timestamp=now_str,
            event="Product Condition Graded",
            details=f"Assigned Grade {grading.grade} (AI grading confidence: {grading.confidence:.0%}).",
        ),
        PassportEvent(
            timestamp=now_str,
            event="Optimal Circular Path Evaluated",
            details=f"Decision: {cie.decision} (Expected economic recovery: ${cie.expected_recovery/100:.2f}).",
        ),
    ]

    # 4. Inspection History
    inspection_history = [
        {
            "date": now_str[:10],
            "inspector": "Gemini Vision AI Engine",
            "findings": f"Grade: {grading.grade}, confidence: {grading.confidence:.1%}. Identified {len(grading.defects)} defect(s).",
            "passed": grading.grade in ("A", "B", "C"),
        }
    ]

    # 5. Return History (synthetic history of this serial/product)
    return_history = [
        {
            "date": return_req.created_at.strftime("%Y-%m-%d"),
            "reason": return_req.reason_category,
            "outcome": cie.decision,
        }
    ]

    # Clean sustainability impact
    sustainability = calculate_sustainability(
        decision=cie.decision,
        category=product.category,
        original_price=product.original_price,
    )

    passport_id = uuid.uuid4()
    db_passport = ProductPassport(
        id=passport_id,
        return_request_id=request_uuid,
        product_id=product.id,
        trust_score=breakdown.total,
        trust_score_breakdown={
            "condition_confidence": breakdown.condition_confidence,
            "refurbishment_quality": breakdown.refurbishment_quality,
            "category_reliability": breakdown.category_reliability,
            "ai_confidence": breakdown.ai_confidence,
            "total": breakdown.total,
        },
        grade=grading.grade,
        ai_decision=cie.decision,
        refurbishment_actions=grading.refurbishment_needed,
        sustainability_impact={
            "co2_saved": sustainability.co2_saved,
            "water_saved": sustainability.water_saved,
            "waste_diverted": sustainability.waste_diverted,
            "circularity_score": sustainability.circularity_score,
        },
        timeline=[t.model_dump() for t in timeline],
        return_history=return_history,
        inspection_history=inspection_history,
        created_at=datetime.utcnow(),
    )

    db.add(db_passport)
    return_req.status = ReturnStatus.passport_created.value
    return_req.updated_at = datetime.utcnow()
    await db.flush()

    return db_passport

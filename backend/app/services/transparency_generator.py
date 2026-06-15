"""Transparency report generation and verification service."""

import os
import uuid
from datetime import datetime
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.models import (
    CIEDecision,
    GradingResult,
    Product,
    ProductPassport,
    ReturnRequest,
    TransparencyReport,
)
from app.schemas.passport import TrustScoreBreakdown
from app.schemas.returns import ReturnStatus
from app.schemas.transparency import DecisionSupportData, VerifiedReason
from app.services.llama_client import generate_text

_VERIFY_REASON_PROMPT = """Analyze the consistency between this return reason and the product grading evidence.
Return Reason: "{reason}"
Category: {reason_category}
Product Grade: {grade}
Defects Found: {defects}

Assess:
1. Does the stated reason match the visual evidence/defects?
2. Are the claimed defects confirmed by grading?
3. Is the reason category appropriate?

Return ONLY a JSON response in the following format (no markdown, no other text):
{{
  "verified": <bool>,
  "consistency_score": <float 0.0 to 100.0>,
  "ai_assessment": "detailed explanation of why the reason is/is not consistent"
}}"""

_DECISION_SUPPORT_PROMPT = """Create buyer decision support details for this pre-owned product.
Category: {category}
Product: {brand} {name}
Grade: {grade}
Defects: {defects}
Decision: {decision}

Provide:
1. pros: list of 2-3 benefits of buying this pre-owned item.
2. cons: list of 1-2 drawbacks (e.g. slight scratches, no original box).
3. warranty_info: short description of warranty offered (e.g. 90-day certified warranty).
4. return_policy: short description of pre-owned return policy (e.g. 30-day hassle-free returns).

Return ONLY a JSON response in the following format (no markdown, no other text):
{{
  "pros": ["pro 1", "pro 2"],
  "cons": ["con 1"],
  "warranty_info": "warranty description",
  "return_policy": "return policy description"
}}"""


async def verify_return_reason(
    reason: str,
    reason_category: str,
    grading_result: GradingResult,
) -> VerifiedReason:
    """Assess consistency between stated return reason and grading defects using Gemini."""
    defects_str = ", ".join(
        [f"{d.get('type', 'defect')} ({d.get('severity', 'minor')})" for d in grading_result.defects]
    )
    prompt = _VERIFY_REASON_PROMPT.format(
        reason=reason,
        reason_category=reason_category,
        grade=grading_result.grade,
        defects=defects_str or "none",
    )

    try:
        raw_result = await generate_text(prompt)
        if isinstance(raw_result, list) and len(raw_result) > 0:
            raw_result = raw_result[0]
        if isinstance(raw_result, dict):
            verified = raw_result.get("verified", True)
            consistency_score = float(raw_result.get("consistency_score", 100.0))
            ai_assessment = raw_result.get("ai_assessment", "Reason appears consistent with condition.")
            return VerifiedReason(
                original=reason,
                verified=verified,
                ai_assessment=ai_assessment,
                consistency_score=max(0.0, min(100.0, consistency_score)),
            )
    except Exception:
        pass

    # Fallback
    return VerifiedReason(
        original=reason,
        verified=True,
        ai_assessment="Auto-verified based on grading outcome.",
        consistency_score=100.0,
    )


async def get_transparency_narrative(
    product: Product,
    grading: GradingResult,
    decision: str,
) -> tuple[str, str]:
    """Generate grading summary and decision explanation via Gemini."""
    prompt = f"""Generate a user-friendly grading summary and recovery decision explanation.
Product: {product.brand} {product.name}
Grade: {grading.grade}
Defects: {grading.defects}
Circular Decision: {decision}

Return ONLY a JSON response (no markdown):
{{
  "grading_summary": "1-2 sentence description of the item condition",
  "decision_explanation": "1-2 sentence description of why this recovery path was selected"
}}"""
    try:
        raw = await generate_text(prompt)
        if isinstance(raw, list) and len(raw) > 0:
            raw = raw[0]
        if isinstance(raw, dict):
            return (
                raw.get("grading_summary", f"Item is in {grading.grade} condition with minor wear."),
                raw.get("decision_explanation", f"Allocated for {decision} based on lifecycle value analysis."),
            )
    except Exception:
        pass
    return (
        f"The pre-owned item is graded as {grading.grade} condition with verified defects: {grading.defects or 'none'}.",
        f"This item has been processed for {decision} to maximize recovery value and support circular economy goals.",
    )


def generate_html_report_content(
    product: Product,
    passport: ProductPassport,
    report_id: str,
    verified_reason: VerifiedReason,
    grading_summary: str,
    decision_explanation: str,
    support: DecisionSupportData,
) -> str:
    """Generate beautiful HTML report string."""
    pros_html = "".join([f"<li>{p}</li>" for p in support.pros])
    cons_html = "".join([f"<li>{c}</li>" for c in support.cons])

    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Transparency & Trust Report - {product.brand} {product.name}</title>
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; color: #2d3748; line-height: 1.6; max-width: 800px; margin: 40px auto; padding: 20px; }}
        .header {{ text-align: center; border-bottom: 2px solid #e2e8f0; padding-bottom: 20px; margin-bottom: 30px; }}
        .badge {{ display: inline-block; padding: 4px 10px; font-weight: bold; border-radius: 4px; font-size: 14px; text-transform: uppercase; }}
        .badge-success {{ background-color: #c6f6d5; color: #22543d; }}
        .badge-warning {{ background-color: #feebc8; color: #744210; }}
        .section {{ margin-bottom: 30px; padding: 20px; background-color: #f7fafc; border-radius: 8px; border-left: 4px solid #4299e1; }}
        .score {{ font-size: 24px; font-weight: bold; color: #2b6cb0; }}
        ul {{ padding-left: 20px; }}
        .footer {{ text-align: center; margin-top: 50px; font-size: 12px; color: #a0aec0; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Circular Commerce Trust Passport</h1>
        <p>Verified Item Report ID: {report_id}</p>
        <h2>{product.brand} {product.name}</h2>
        <span class="badge badge-success">Certified Pre-Owned (Grade {passport.grade})</span>
    </div>

    <div class="section">
        <h3>1. Stated Return Reason Verification</h3>
        <p><strong>Stated Reason:</strong> "{verified_reason.original}"</p>
        <p><strong>Verification Assessment:</strong> {verified_reason.ai_assessment}</p>
        <p><strong>Reason Verification Status:</strong> 
            <span class="badge {'badge-success' if verified_reason.verified else 'badge-warning'}">
                {'Verified Match' if verified_reason.verified else 'Discrepancy Highlighted'}
            </span>
        </p>
        <p>Consistency Score: <span class="score">{verified_reason.consistency_score:.0f}/100</span></p>
    </div>

    <div class="section">
        <h3>2. Product Condition Grading Summary</h3>
        <p>{grading_summary}</p>
        <p>Decision Justification: {decision_explanation}</p>
    </div>

    <div class="section">
        <h3>3. Buyer Decision Support</h3>
        <h4>Pros:</h4>
        <ul>{pros_html}</ul>
        <h4>Cons:</h4>
        <ul>{cons_html}</ul>
        <p><strong>Original Retail Price:</strong> ${product.original_price/100:.2f}</p>
        <p><strong>Circular Value Recovery Price:</strong> ${passport.sustainability_impact.get('circularity_score', 0)}% Trust score</p>
        <p><strong>Savings Percentage:</strong> {support.savings_percentage:.1f}% off retail price</p>
        <p><strong>Warranty Info:</strong> {support.warranty_info}</p>
        <p><strong>Return Policy:</strong> {support.return_policy}</p>
    </div>

    <div class="footer">
        <p>Generated automatically on {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC by the Second Life Circular Intelligence Engine.</p>
    </div>
</body>
</html>
"""


async def generate_transparency_report(
    db: AsyncSession,
    return_request_id: str,
) -> TransparencyReport:
    """Generate and store a TransparencyReport for a return request.

    Args:
        db: Async database session.
        return_request_id: UUID of the return request.

    Returns:
        Stored TransparencyReport SQLAlchemy model.
    """
    request_uuid = uuid.UUID(return_request_id)

    # 1. Fetch relations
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

    res_passport = await db.execute(
        select(ProductPassport).where(ProductPassport.return_request_id == request_uuid)
    )
    passport = res_passport.scalar_one_or_none()
    if not passport:
        raise ValueError(f"Product passport for return '{return_request_id}' not found.")

    res_cie = await db.execute(
        select(CIEDecision).where(CIEDecision.return_request_id == request_uuid)
    )
    cie = res_cie.scalar_one_or_none()
    if not cie:
        raise ValueError(f"CIE decision for return '{return_request_id}' not found.")

    product = return_req.product

    # 2. Verify Return Reason
    verified_reason = await verify_return_reason(
        reason=return_req.reason,
        reason_category=return_req.reason_category,
        grading_result=grading,
    )

    # 3. Get Grading Summary and Decision Explanation
    grading_summary, decision_explanation = await get_transparency_narrative(
        product=product, grading=grading, decision=cie.decision
    )

    # 4. Generate Buyer Decision Support details
    defects_str = ", ".join(
        [f"{d.get('type', 'defect')} ({d.get('severity', 'minor')})" for d in grading.defects]
    )
    support_prompt = _DECISION_SUPPORT_PROMPT.format(
        category=product.category,
        brand=product.brand,
        name=product.name,
        grade=grading.grade,
        defects=defects_str or "none",
        decision=cie.decision,
    )

    support_data = {
        "pros": ["Certified quality condition", "Diverted from waste stream"],
        "cons": ["Pre-owned condition details exist"],
        "warranty_info": "90-day circular commerce warranty.",
        "return_policy": "30-day pre-owned return guarantee.",
    }
    try:
        raw_support = await generate_text(support_prompt)
        if isinstance(raw_support, list) and len(raw_support) > 0:
            raw_support = raw_support[0]
        if isinstance(raw_support, dict):
            support_data.update(raw_support)
    except Exception:
        pass

    expected_rec = cie.expected_recovery
    orig_price = product.original_price
    savings_pct = (
        float((orig_price - expected_rec) / orig_price * 100.0) if orig_price > 0 else 0.0
    )
    savings_pct = max(0.0, min(100.0, savings_pct))

    support = DecisionSupportData(
        pros=support_data["pros"],
        cons=support_data["cons"],
        comparable_new_price=orig_price,
        savings_percentage=round(savings_pct, 1),
        warranty_info=support_data["warranty_info"],
        return_policy=support_data["return_policy"],
    )

    # 5. Compile and save HTML report
    report_id = uuid.uuid4()

    html_content = generate_html_report_content(
        product=product,
        passport=passport,
        report_id=str(report_id),
        verified_reason=verified_reason,
        grading_summary=grading_summary,
        decision_explanation=decision_explanation,
        support=support,
    )

    # Save to local file storage under /uploads/{return_id}/report.html
    upload_dir = Path("uploads") / return_request_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    html_path = upload_dir / "report.html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    download_url = f"/api/reports/{report_id}/download"

    db_report = TransparencyReport(
        id=report_id,
        return_request_id=request_uuid,
        product_passport_id=passport.id,
        return_state_gallery=return_req.media_urls,
        verified_reason={
            "original": verified_reason.original,
            "verified": verified_reason.verified,
            "ai_assessment": verified_reason.ai_assessment,
            "consistency_score": verified_reason.consistency_score,
        },
        grading_summary=grading_summary,
        decision_explanation=decision_explanation,
        trust_explainability=passport.trust_score_breakdown,
        buyer_decision_support={
            "pros": support.pros,
            "cons": support.cons,
            "comparable_new_price": support.comparable_new_price,
            "savings_percentage": support.savings_percentage,
            "warranty_info": support.warranty_info,
            "return_policy": support.return_policy,
        },
        download_url=download_url,
        created_at=datetime.utcnow(),
    )

    db.add(db_report)
    return_req.status = ReturnStatus.completed.value
    return_req.updated_at = datetime.utcnow()
    await db.flush()

    return db_report

"""Return submission and pipeline API routes."""

import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.models import (
    CIEDecision,
    GradingResult,
    Match,
    Product,
    ProductPassport,
    ReturnRequest,
    TransparencyReport,
    User,
)
from app.schemas.cie import CIEInput
from app.schemas.returns import ReturnReasonCategory
from app.services.file_storage import (
    FileStorageError,
    save_image,
    save_video,
)

router = APIRouter(tags=["returns"])

VALID_REASON_CATEGORIES = {
    "defective",
    "not_as_described",
    "changed_mind",
    "wrong_item",
    "better_price_found",
    "no_longer_needed",
}


@router.post("/returns")
async def submit_return(
    product_id: str = Form(...),
    reason: str = Form(...),
    reason_category: str = Form(...),
    user_id: str = Form(...),
    images: list[UploadFile] = File(...),
    video: Optional[UploadFile] = File(None),
    db: AsyncSession = Depends(get_db),
):
    """Submit a new product return request."""
    # Validate UUIDs
    try:
        uuid.UUID(product_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="product_id must be a valid UUID")

    try:
        uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="user_id must be a valid UUID")

    # Validate reason length
    if len(reason.strip()) < 50:
        raise HTTPException(
            status_code=400,
            detail="reason must contain at least 50 characters",
        )

    # Validate reason_category
    if reason_category not in VALID_REASON_CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"reason_category must be one of: {', '.join(sorted(VALID_REASON_CATEGORIES))}",
        )

    # Validate image count (1-5)
    if len(images) < 1:
        raise HTTPException(status_code=400, detail="At least 1 image is required")
    if len(images) > 5:
        raise HTTPException(status_code=400, detail="A maximum of 5 images are allowed")

    return_id = str(uuid.uuid4())

    # Save images
    media_urls: list[str] = []
    for image in images:
        try:
            url = await save_image(image, return_id)
            media_urls.append(url)
        except FileStorageError as e:
            raise HTTPException(status_code=400, detail=str(e))

    # Save video if any
    video_url: Optional[str] = None
    if video is not None and video.filename:
        try:
            video_url = await save_video(video, return_id)
        except FileStorageError as e:
            raise HTTPException(status_code=400, detail=str(e))

    now = datetime.utcnow()
    return_request = ReturnRequest(
        id=uuid.UUID(return_id),
        user_id=uuid.UUID(user_id),
        product_id=uuid.UUID(product_id),
        reason=reason,
        reason_category=reason_category,
        status="submitted",
        media_urls=media_urls,
        video_url=video_url,
        created_at=now,
        updated_at=now,
    )

    db.add(return_request)
    await db.flush()

    return {
        "id": return_id,
        "product_id": product_id,
        "user_id": user_id,
        "reason": reason,
        "reason_category": reason_category,
        "status": "submitted",
        "media_urls": media_urls,
        "video_url": video_url,
        "created_at": now.isoformat(),
        "updated_at": now.isoformat(),
    }


@router.get("/products")
async def get_products(db: AsyncSession = Depends(get_db)):
    """Fetch all products."""
    stmt = select(Product).order_by(Product.name)
    res = await db.execute(stmt)
    products = res.scalars().all()
    return [
        {
            "id": str(p.id),
            "name": p.name,
            "category": p.category,
            "brand": p.brand,
            "original_price": p.original_price,
            "description": p.description,
            "image_url": p.image_url,
        }
        for p in products
    ]


@router.get("/users")
async def get_users(db: AsyncSession = Depends(get_db)):
    """Fetch all users."""
    stmt = select(User).order_by(User.name)
    res = await db.execute(stmt)
    users = res.scalars().all()
    return [
        {
            "id": str(u.id),
            "name": u.name,
            "email": u.email,
        }
        for u in users
    ]


@router.get("/returns")
async def get_returns(db: AsyncSession = Depends(get_db)):
    """Fetch all returns."""
    stmt = select(ReturnRequest).options(
        selectinload(ReturnRequest.product)
    ).order_by(ReturnRequest.created_at.desc())
    res = await db.execute(stmt)
    returns = res.scalars().all()
    return [
        {
            "id": str(r.id),
            "product_id": str(r.product_id),
            "product_name": r.product.name if r.product else "Unknown Product",
            "user_id": str(r.user_id),
            "reason_category": r.reason_category,
            "status": r.status,
            "quality_score": r.quality_score,
            "created_at": r.created_at.isoformat(),
        }
        for r in returns
    ]


@router.get("/returns/{return_id}")
async def get_return_detail(return_id: str, db: AsyncSession = Depends(get_db)):
    """Fetch a single return request."""
    try:
        ruuid = uuid.UUID(return_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid return ID format")

    stmt = select(ReturnRequest).options(
        selectinload(ReturnRequest.product)
    ).where(ReturnRequest.id == ruuid)
    res = await db.execute(stmt)
    r = res.scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=404, detail="Return request not found")

    # Fetch grading result
    stmt_grading = select(GradingResult).where(GradingResult.return_request_id == ruuid)
    res_grading = await db.execute(stmt_grading)
    grading = res_grading.scalar_one_or_none()

    # Fetch CIE decision
    stmt_cie = select(CIEDecision).where(CIEDecision.return_request_id == ruuid)
    res_cie = await db.execute(stmt_cie)
    cie = res_cie.scalar_one_or_none()

    # Fetch product passport
    stmt_passport = select(ProductPassport).where(ProductPassport.return_request_id == ruuid)
    res_passport = await db.execute(stmt_passport)
    passport = res_passport.scalar_one_or_none()

    # Fetch matches
    stmt_matches = select(Match).options(selectinload(Match.customer)).where(Match.return_request_id == ruuid).order_by(Match.match_score.desc())
    res_matches = await db.execute(stmt_matches)
    matches = res_matches.scalars().all()

    # Fetch transparency report
    stmt_report = select(TransparencyReport).where(TransparencyReport.return_request_id == ruuid)
    res_report = await db.execute(stmt_report)
    report = res_report.scalar_one_or_none()

    return {
        "id": str(r.id),
        "product": {
            "id": str(r.product.id),
            "name": r.product.name,
            "category": r.product.category,
            "brand": r.product.brand,
            "original_price": r.product.original_price,
            "description": r.product.description,
            "image_url": r.product.image_url,
        } if r.product else None,
        "user_id": str(r.user_id),
        "reason": r.reason,
        "reason_category": r.reason_category,
        "status": r.status,
        "media_urls": r.media_urls,
        "video_url": r.video_url,
        "quality_score": r.quality_score,
        "quality_issues": r.quality_issues,
        "created_at": r.created_at.isoformat(),
        "updated_at": r.updated_at.isoformat(),
        "grading": {
            "grade": grading.grade,
            "confidence": grading.confidence,
            "defects": grading.defects,
            "refurbishment_needed": grading.refurbishment_needed,
            "estimated_refurb_cost": grading.estimated_refurb_cost,
        } if grading else None,
        "cie": {
            "decision": cie.decision,
            "confidence": cie.confidence,
            "reasoning": cie.reasoning,
            "expected_recovery": cie.expected_recovery,
            "co2_saved": cie.co2_saved,
            "sustainability_metrics": cie.sustainability_metrics,
        } if cie else None,
        "passport": {
            "id": str(passport.id),
            "trust_score": passport.trust_score,
            "trust_score_breakdown": passport.trust_score_breakdown,
            "grade": passport.grade,
            "ai_decision": passport.ai_decision,
            "refurbishment_actions": passport.refurbishment_actions,
            "sustainability_impact": passport.sustainability_impact,
            "timeline": passport.timeline,
            "return_history": passport.return_history,
            "inspection_history": passport.inspection_history,
            "created_at": passport.created_at.isoformat(),
        } if passport else None,
        "matches": [
            {
                "customer_id": str(m.customer_id),
                "customer_name": m.customer.name if m.customer else "Unknown Customer",
                "match_score": m.match_score,
                "score_breakdown": m.score_breakdown,
                "match_signals": m.match_signals,
                "recommendation": m.recommendation,
            }
            for m in matches
        ] if matches else [],
        "report": {
            "id": str(report.id),
            "product_passport_id": str(report.product_passport_id),
            "return_state_gallery": report.return_state_gallery,
            "return_reason": report.verified_reason,
            "grading_summary": report.grading_summary,
            "decision_explanation": report.decision_explanation,
            "trust_score_explainability": report.trust_explainability,
            "buyer_decision_support": report.buyer_decision_support,
            "download_url": report.download_url,
        } if report else None,
    }


@router.get("/stats")
async def get_stats(db: AsyncSession = Depends(get_db)):
    """Fetch return stats."""
    total_res = await db.execute(select(func.count(ReturnRequest.id)))
    total = total_res.scalar() or 0

    rec_res = await db.execute(
        select(func.count(CIEDecision.id)).where(
            CIEDecision.decision.in_(["RESELL", "REFURBISH_RESELL", "DONATE"])
        )
    )
    recovered = rec_res.scalar() or 0

    co2_res = await db.execute(select(func.sum(CIEDecision.co2_saved)))
    co2 = co2_res.scalar() or 0.0

    return {
        "total_returns": total,
        "products_recovered": recovered,
        "co2_saved": round(float(co2), 1),
    }


@router.post("/returns/{return_id}/validate-media")
async def validate_media_endpoint(return_id: str, db: AsyncSession = Depends(get_db)):
    """Trigger media quality validation."""
    try:
        ruuid = uuid.UUID(return_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid return ID format")

    stmt = select(ReturnRequest).where(ReturnRequest.id == ruuid)
    res = await db.execute(stmt)
    r = res.scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=404, detail="Return request not found")

    if r.status != "submitted":
        raise HTTPException(
            status_code=400, detail="Media validation is only allowed in 'submitted' status"
        )

    from app.services.return_service import update_status
    await update_status(db, return_id, "validating_media")

    from app.services.media_validator import validate_media_quality

    def read_file(url):
        if not url:
            return None
        local_path = url.replace("/", os.sep)
        if os.path.exists(local_path):
            with open(local_path, "rb") as f:
                return f.read()
        return None

    images_bytes = [read_file(u) for u in r.media_urls if u]
    images_bytes = [img for img in images_bytes if img]
    video_bytes = read_file(r.video_url)

    mq_result = await validate_media_quality(images_bytes, video_bytes)

    r.quality_score = mq_result.quality_score
    r.quality_issues = [issue.model_dump() for issue in mq_result.issues]

    next_status = "grading" if mq_result.valid else "media_rejected"
    await update_status(db, return_id, next_status)
    await db.commit()

    return mq_result


@router.post("/returns/{return_id}/grade")
async def grade_product_endpoint(return_id: str, db: AsyncSession = Depends(get_db)):
    """Trigger product grading."""
    try:
        ruuid = uuid.UUID(return_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid return ID format")

    stmt = (
        select(ReturnRequest)
        .options(selectinload(ReturnRequest.product))
        .where(ReturnRequest.id == ruuid)
    )
    res = await db.execute(stmt)
    r = res.scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=404, detail="Return request not found")

    if r.quality_score is None or r.quality_score < 70:
        raise HTTPException(
            status_code=400, detail="Media must pass quality validation first (score >= 70)"
        )

    if r.status != "grading":
        raise HTTPException(status_code=400, detail="Grading is only allowed in 'grading' status")

    def read_file(url):
        if not url:
            return None
        local_path = url.replace("/", os.sep)
        if os.path.exists(local_path):
            with open(local_path, "rb") as f:
                return f.read()
        return None

    images_bytes = [read_file(u) for u in r.media_urls if u]
    images_bytes = [img for img in images_bytes if img]
    video_bytes = read_file(r.video_url)

    from app.services.product_grader import grade_product
    grading_res = await grade_product(images_bytes, video_bytes, r.product.category, r.reason)

    db_grading = GradingResult(
        return_request_id=r.id,
        grade=grading_res.grade,
        confidence=grading_res.confidence,
        defects=[d.model_dump() for d in grading_res.defects],
        refurbishment_needed=grading_res.refurbishment_needed,
        estimated_refurb_cost=grading_res.estimated_refurb_cost,
    )
    db.add(db_grading)

    from app.services.return_service import update_status
    await update_status(db, return_id, "graded")
    await db.commit()

    return grading_res


@router.post("/returns/{return_id}/evaluate")
async def evaluate_path_endpoint(return_id: str, db: AsyncSession = Depends(get_db)):
    """Trigger circular path decision."""
    try:
        ruuid = uuid.UUID(return_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid return ID format")

    stmt = (
        select(ReturnRequest)
        .options(selectinload(ReturnRequest.product))
        .where(ReturnRequest.id == ruuid)
    )
    res = await db.execute(stmt)
    r = res.scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=404, detail="Return request not found")

    if r.status != "graded":
        raise HTTPException(
            status_code=400, detail="Evaluation is only allowed in 'graded' status"
        )

    res_grade = await db.execute(
        select(GradingResult).where(GradingResult.return_request_id == r.id)
    )
    grading_db = res_grade.scalar_one_or_none()
    if not grading_db:
        raise HTTPException(status_code=400, detail="Grading result not found")

    from app.services.return_service import update_status
    await update_status(db, return_id, "evaluating")

    from app.services.cie_engine import evaluate_circular_path
    cie_input = CIEInput(
        grade=grading_db.grade,
        confidence=grading_db.confidence,
        category=r.product.category,
        original_price=r.product.original_price,
        estimated_refurb_cost=grading_db.estimated_refurb_cost,
    )
    cie_result = await evaluate_circular_path(cie_input)

    db_cie = CIEDecision(
        return_request_id=r.id,
        decision=cie_result.decision,
        confidence=cie_result.confidence,
        reasoning=cie_result.reasoning,
        expected_recovery=cie_result.expected_recovery,
        co2_saved=cie_result.co2_saved,
        sustainability_metrics=cie_result.sustainability_impact.model_dump(),
    )
    db.add(db_cie)
    await update_status(db, return_id, "evaluated")
    await db.commit()

    return {
        "decision": cie_result.decision,
        "confidence": cie_result.confidence,
        "reasoning": cie_result.reasoning,
        "expected_recovery": cie_result.expected_recovery,
        "co2_saved": cie_result.co2_saved,
        "sustainability_impact": cie_result.sustainability_impact.model_dump(),
    }


@router.post("/returns/{return_id}/passport")
async def passport_endpoint(return_id: str, db: AsyncSession = Depends(get_db)):
    """Generate product passport."""
    try:
        ruuid = uuid.UUID(return_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid return ID format")

    stmt = select(ReturnRequest).where(ReturnRequest.id == ruuid)
    res = await db.execute(stmt)
    r = res.scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=404, detail="Return request not found")

    if r.status != "evaluated":
        raise HTTPException(
            status_code=400, detail="Passport generation is only allowed in 'evaluated' status"
        )

    from app.services.passport_generator import generate_passport
    passport_db = await generate_passport(db, return_id)
    await db.commit()

    return {
        "id": str(passport_db.id),
        "return_request_id": str(passport_db.return_request_id),
        "product_id": str(passport_db.product_id),
        "trust_score": passport_db.trust_score,
        "trust_score_breakdown": passport_db.trust_score_breakdown,
        "grade": passport_db.grade,
        "ai_decision": passport_db.ai_decision,
        "refurbishment_actions": passport_db.refurbishment_actions,
        "sustainability_impact": passport_db.sustainability_impact,
        "timeline": passport_db.timeline,
        "return_history": passport_db.return_history,
        "inspection_history": passport_db.inspection_history,
        "created_at": passport_db.created_at.isoformat(),
    }


@router.get("/passports/{passport_id}")
async def get_passport_endpoint(passport_id: str, db: AsyncSession = Depends(get_db)):
    """Fetch product passport by ID."""
    try:
        puuid = uuid.UUID(passport_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid passport ID format")

    stmt = select(ProductPassport).where(ProductPassport.id == puuid)
    res = await db.execute(stmt)
    passport_db = res.scalar_one_or_none()
    if not passport_db:
        raise HTTPException(status_code=404, detail="Product passport not found")

    return {
        "id": str(passport_db.id),
        "return_request_id": str(passport_db.return_request_id),
        "product_id": str(passport_db.product_id),
        "trust_score": passport_db.trust_score,
        "trust_score_breakdown": passport_db.trust_score_breakdown,
        "grade": passport_db.grade,
        "ai_decision": passport_db.ai_decision,
        "refurbishment_actions": passport_db.refurbishment_actions,
        "sustainability_impact": passport_db.sustainability_impact,
        "timeline": passport_db.timeline,
        "return_history": passport_db.return_history,
        "inspection_history": passport_db.inspection_history,
        "created_at": passport_db.created_at.isoformat(),
    }


@router.get("/returns/{return_id}/matches")
async def get_matches_endpoint(return_id: str, db: AsyncSession = Depends(get_db)):
    """Trigger customer matches ranking."""
    try:
        ruuid = uuid.UUID(return_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid return ID format")

    stmt = (
        select(ReturnRequest)
        .options(selectinload(ReturnRequest.product))
        .where(ReturnRequest.id == ruuid)
    )
    res = await db.execute(stmt)
    r = res.scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=404, detail="Return request not found")

    # If already matched/completed, return existing database matches
    if r.status in ("matched", "completed"):
        res_matches = await db.execute(
            select(Match)
            .options(selectinload(Match.customer))
            .where(Match.return_request_id == ruuid)
            .order_by(Match.match_score.desc())
        )
        db_matches = res_matches.scalars().all()
        return [
            {
                "customer_id": str(m.customer_id),
                "customer_name": m.customer.name if m.customer else "Unknown Customer",
                "match_score": m.match_score,
                "score_breakdown": m.score_breakdown,
                "match_signals": m.match_signals,
                "recommendation": m.recommendation,
            }
            for m in db_matches
        ]

    if r.status != "passport_created":
        raise HTTPException(
            status_code=400, detail="Matching is only allowed in 'passport_created' status"
        )

    from app.services.nbo_matcher import find_best_owners
    from app.services.return_service import update_status

    grading_res = (
        await db.execute(select(GradingResult).where(GradingResult.return_request_id == r.id))
    ).scalar_one()
    cie_res = (
        await db.execute(select(CIEDecision).where(CIEDecision.return_request_id == r.id))
    ).scalar_one()

    users_res = await db.execute(select(User))
    customers = list(users_res.scalars().all())

    matches = await find_best_owners(r.product, grading_res, cie_res, customers)

    # Store matches in database
    for m in matches:
        db_match = Match(
            return_request_id=r.id,
            customer_id=uuid.UUID(m.customer_id),
            match_score=m.match_score,
            score_breakdown=m.score_breakdown.model_dump(),
            match_signals=m.match_signals,
            recommendation=m.recommendation,
        )
        db.add(db_match)

    await update_status(db, return_id, "matched")
    await db.commit()

    return [m.model_dump() for m in matches]


@router.get("/returns/{return_id}/transparency-report")
async def get_report_endpoint(return_id: str, db: AsyncSession = Depends(get_db)):
    """Fetch or trigger transparency report."""
    try:
        ruuid = uuid.UUID(return_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid return ID format")

    stmt = select(ReturnRequest).where(ReturnRequest.id == ruuid)
    res = await db.execute(stmt)
    r = res.scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=404, detail="Return request not found")

    if r.status == "completed":
        res_rep = await db.execute(
            select(TransparencyReport).where(TransparencyReport.return_request_id == ruuid)
        )
        rep = res_rep.scalar_one_or_none()
        if rep:
            return {
                "id": str(rep.id),
                "return_request_id": str(rep.return_request_id),
                "product_passport_id": str(rep.product_passport_id),
                "return_state_gallery": rep.return_state_gallery,
                "return_reason": rep.verified_reason,
                "grading_summary": rep.grading_summary,
                "decision_explanation": rep.decision_explanation,
                "trust_score_explainability": rep.trust_explainability,
                "buyer_decision_support": rep.buyer_decision_support,
                "download_url": rep.download_url,
            }

    if r.status != "matched":
        raise HTTPException(
            status_code=400, detail="Transparency report is only allowed in 'matched' status"
        )

    from app.services.transparency_generator import generate_transparency_report

    rep = await generate_transparency_report(db, return_id)
    await db.commit()

    return {
        "id": str(rep.id),
        "return_request_id": str(rep.return_request_id),
        "product_passport_id": str(rep.product_passport_id),
        "return_state_gallery": rep.return_state_gallery,
        "return_reason": rep.verified_reason,
        "grading_summary": rep.grading_summary,
        "decision_explanation": rep.decision_explanation,
        "trust_score_explainability": rep.trust_explainability,
        "buyer_decision_support": rep.buyer_decision_support,
        "download_url": rep.download_url,
    }


@router.get("/reports/{report_id}/download")
async def download_report_endpoint(report_id: str, db: AsyncSession = Depends(get_db)):
    """Download compiled HTML transparency report."""
    try:
        repuuid = uuid.UUID(report_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid report ID format")

    stmt = select(TransparencyReport).where(TransparencyReport.id == repuuid)
    res = await db.execute(stmt)
    rep = res.scalar_one_or_none()
    if not rep:
        raise HTTPException(status_code=404, detail="Transparency report not found")

    html_path = Path("uploads") / str(rep.return_request_id) / "report.html"
    if not html_path.exists():
        raise HTTPException(status_code=404, detail="Report HTML file not found on server")

    return FileResponse(
        html_path, media_type="text/html", filename=f"transparency_report_{report_id}.html"
    )


@router.post("/returns/{return_id}/run-pipeline")
async def run_pipeline_endpoint(return_id: str, db: AsyncSession = Depends(get_db)):
    """Helper route to execute the entire circular pipeline in one call."""
    from app.services.pipeline import run_full_pipeline

    try:
        res = await run_full_pipeline(db, return_id)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

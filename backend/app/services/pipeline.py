"""Pipeline orchestration and state management service."""

import os
import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.models import ReturnRequest, User, GradingResult, CIEDecision, Match
from app.schemas.cie import CIEInput
from app.schemas.returns import ReturnStatus
from app.services.cie_engine import evaluate_circular_path
from app.services.media_validator import validate_media_quality
from app.services.nbo_matcher import find_best_owners
from app.services.passport_generator import generate_passport
from app.services.product_grader import grade_product
from app.services.return_service import STATE_TRANSITIONS, update_status
from app.services.transparency_generator import generate_transparency_report


def validate_transition(current_status: str, target_status: str) -> bool:
    """Validate if a status transition is allowed in the state machine."""
    if target_status == "processing_error":
        return True
    allowed = STATE_TRANSITIONS.get(current_status, set())
    return target_status in allowed


async def run_full_pipeline(
    db: AsyncSession,
    return_id: str,
) -> dict:
    """Orchestrate the linear return request processing pipeline step-by-step.

    Transitions return status:
        submitted -> validating_media -> grading -> graded -> evaluating ->
        evaluated -> passport_created -> matched -> completed.
    """
    import uuid
    if isinstance(return_id, str):
        try:
            return_uuid = uuid.UUID(return_id)
        except ValueError:
            raise ValueError(f"Invalid return ID format: {return_id}")
    else:
        return_uuid = return_id

    # 1. Fetch return request and verify
    stmt = (
        select(ReturnRequest)
        .options(selectinload(ReturnRequest.product))
        .where(ReturnRequest.id == return_uuid)
    )
    res = await db.execute(stmt)
    return_req = res.scalar_one_or_none()
    if not return_req:
        raise ValueError(f"Return request '{return_id}' not found.")

    # Helper function to read file bytes
    def read_media_bytes(url: str | None) -> bytes | None:
        if not url:
            return None
        # Convert web style path to local file path
        local_path = url.replace("/", os.sep)
        if os.path.exists(local_path):
            with open(local_path, "rb") as f:
                return f.read()
        return None

    # Load media files
    images_bytes = []
    for m_url in return_req.media_urls or []:
        data = read_media_bytes(m_url)
        if data:
            images_bytes.append(data)

    video_bytes = read_media_bytes(return_req.video_url)

    try:
        # Step 2: Validate Media Quality
        if return_req.status == ReturnStatus.submitted.value:
            await update_status(db, return_id, ReturnStatus.validating_media.value)
            # Perform verification
            mq_result = await validate_media_quality(images_bytes, video_bytes)

            # Update request details
            return_req.quality_score = mq_result.quality_score
            return_req.quality_issues = [issue.model_dump() for issue in mq_result.issues]

            if not mq_result.valid:
                await update_status(db, return_id, ReturnStatus.media_rejected.value)
                await db.commit()
                return {"status": ReturnStatus.media_rejected.value, "result": mq_result.model_dump()}

            await update_status(db, return_id, ReturnStatus.grading.value)

        # Step 3: Product Grading
        if return_req.status == ReturnStatus.grading.value:
            grading_res = await grade_product(
                images=images_bytes,
                video=video_bytes,
                category=return_req.product.category,
                return_reason=return_req.reason,
            )

            # Store in DB
            db_grading = GradingResult(
                return_request_id=return_req.id,
                grade=grading_res.grade,
                confidence=grading_res.confidence,
                defects=[d.model_dump() for d in grading_res.defects],
                refurbishment_needed=grading_res.refurbishment_needed,
                estimated_refurb_cost=grading_res.estimated_refurb_cost,
            )
            db.add(db_grading)
            await update_status(db, return_id, ReturnStatus.graded.value)

        # Step 4: CIE Decision
        if return_req.status == ReturnStatus.graded.value:
            await update_status(db, return_id, ReturnStatus.evaluating.value)

            # Fetch grading result
            res_grade = await db.execute(
                select(GradingResult).where(GradingResult.return_request_id == return_req.id)
            )
            grading_db = res_grade.scalar_one()

            cie_input = CIEInput(
                grade=grading_db.grade,
                confidence=grading_db.confidence,
                category=return_req.product.category,
                original_price=return_req.product.original_price,
                estimated_refurb_cost=grading_db.estimated_refurb_cost,
            )
            cie_result = await evaluate_circular_path(cie_input)

            # Store in DB
            db_cie = CIEDecision(
                return_request_id=return_req.id,
                decision=cie_result.decision,
                confidence=cie_result.confidence,
                reasoning=cie_result.reasoning,
                expected_recovery=cie_result.expected_recovery,
                co2_saved=cie_result.co2_saved,
                sustainability_metrics=cie_result.sustainability_impact.model_dump(),
            )
            db.add(db_cie)
            await update_status(db, return_id, ReturnStatus.evaluated.value)

        # Step 5: Product Passport
        if return_req.status == ReturnStatus.evaluated.value:
            # generate_passport transitions state to passport_created
            await generate_passport(db, return_id)

        # Step 6: Next Best Owner Matcher
        if return_req.status == ReturnStatus.passport_created.value:
            # Query all synthetic users
            users_res = await db.execute(select(User))
            customers = list(users_res.scalars().all())

            # Fetch other entities
            grading_res = (await db.execute(select(GradingResult).where(GradingResult.return_request_id == return_req.id))).scalar_one()
            cie_res = (await db.execute(select(CIEDecision).where(CIEDecision.return_request_id == return_req.id))).scalar_one()

            matches = await find_best_owners(
                product=return_req.product,
                grading=grading_res,
                cie_decision=cie_res,
                customers=customers,
            )

            # Store matches in database
            for m in matches:
                db_match = Match(
                    return_request_id=return_req.id,
                    customer_id=uuid.UUID(m.customer_id),
                    match_score=m.match_score,
                    score_breakdown=m.score_breakdown.model_dump(),
                    match_signals=m.match_signals,
                    recommendation=m.recommendation,
                )
                db.add(db_match)

            await update_status(db, return_id, ReturnStatus.matched.value)

        # Step 7: Transparency Report
        if return_req.status == ReturnStatus.matched.value:
            # generate_transparency_report transitions status to completed
            await generate_transparency_report(db, return_id)

        final_status = return_req.status
        await db.commit()
        return {"status": final_status, "message": "Pipeline completed successfully."}

    except Exception as e:
        # Fallback to processing_error on API failures
        await db.rollback()
        await update_status(db, return_id, "processing_error")
        await db.commit()
        raise e

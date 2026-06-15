"""Return service with strict state machine enforcement."""

import uuid
from datetime import datetime
from typing import Optional

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..models.models import ReturnRequest
from ..schemas.returns import ReturnStatus


# Valid state transitions: current_state -> set of allowed next states
STATE_TRANSITIONS: dict[str, set[str]] = {
    ReturnStatus.submitted.value: {ReturnStatus.validating_media.value},
    ReturnStatus.validating_media.value: {
        ReturnStatus.media_rejected.value,
        ReturnStatus.grading.value,
    },
    ReturnStatus.grading.value: {ReturnStatus.graded.value},
    ReturnStatus.graded.value: {ReturnStatus.evaluating.value},
    ReturnStatus.evaluating.value: {ReturnStatus.evaluated.value},
    ReturnStatus.evaluated.value: {ReturnStatus.passport_created.value},
    ReturnStatus.passport_created.value: {ReturnStatus.matched.value},
    ReturnStatus.matched.value: {ReturnStatus.completed.value},
    # media_rejected is a terminal state (no outgoing transitions besides processing_error)
    ReturnStatus.media_rejected.value: set(),
    ReturnStatus.completed.value: set(),
}

# Any state can transition to processing_error
PROCESSING_ERROR_STATUS = "processing_error"


async def create_return(
    db: AsyncSession,
    *,
    user_id: str,
    product_id: str,
    reason: str,
    reason_category: str,
    media_urls: list[str] | None = None,
    video_url: str | None = None,
) -> ReturnRequest:
    """Create a new return request with status 'submitted'.

    Args:
        db: Async database session.
        user_id: UUID of the user submitting the return.
        product_id: UUID of the product being returned.
        reason: Detailed reason for return (min 50 characters).
        reason_category: One of the allowed reason categories.
        media_urls: List of uploaded image URLs.
        video_url: Optional video URL.

    Returns:
        The newly created ReturnRequest record.

    Raises:
        HTTPException: 400 if validation fails.
    """
    # Validate reason length
    if len(reason.strip()) < 50:
        raise HTTPException(
            status_code=400,
            detail="Reason must contain at least 50 characters.",
        )

    # Validate reason category
    valid_categories = {
        "defective",
        "not_as_described",
        "changed_mind",
        "wrong_item",
        "better_price_found",
        "no_longer_needed",
    }
    if reason_category not in valid_categories:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid reason_category '{reason_category}'. Must be one of: {', '.join(sorted(valid_categories))}.",
        )

    # Validate UUIDs
    try:
        user_uuid = uuid.UUID(user_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid user_id format. Must be a valid UUID.",
        )

    try:
        product_uuid = uuid.UUID(product_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid product_id format. Must be a valid UUID.",
        )

    now = datetime.utcnow()
    return_request = ReturnRequest(
        id=uuid.uuid4(),
        user_id=user_uuid,
        product_id=product_uuid,
        reason=reason,
        reason_category=reason_category,
        status=ReturnStatus.submitted.value,
        media_urls=media_urls or [],
        video_url=video_url,
        created_at=now,
        updated_at=now,
    )

    db.add(return_request)
    await db.flush()
    await db.refresh(return_request)
    return return_request


async def update_status(
    db: AsyncSession,
    return_id: str,
    new_status: str,
) -> ReturnRequest:
    """Update the status of a return request with strict state machine enforcement.

    Args:
        db: Async database session.
        return_id: UUID of the return request to update.
        new_status: The target status to transition to.

    Returns:
        The updated ReturnRequest record.

    Raises:
        HTTPException: 404 if return request not found.
        HTTPException: 400 if the state transition is invalid.
    """
    # Validate return_id format
    try:
        return_uuid = uuid.UUID(return_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid return_id format. Must be a valid UUID.",
        )

    # Fetch the return request
    stmt = select(ReturnRequest).where(ReturnRequest.id == return_uuid)
    result = await db.execute(stmt)
    return_request = result.scalar_one_or_none()

    if return_request is None:
        raise HTTPException(
            status_code=404,
            detail=f"Return request with id '{return_id}' not found.",
        )

    current_status = return_request.status

    # Any state can transition to processing_error
    if new_status == PROCESSING_ERROR_STATUS:
        return_request.status = new_status
        return_request.updated_at = datetime.utcnow()
        await db.flush()
        await db.refresh(return_request)
        return return_request

    # Validate the transition
    allowed_next_states = STATE_TRANSITIONS.get(current_status, set())

    if new_status not in allowed_next_states:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Invalid state transition from '{current_status}' to '{new_status}'. "
                f"Allowed transitions from '{current_status}': "
                f"{sorted(allowed_next_states) if allowed_next_states else 'none (terminal state)'}."
            ),
        )

    return_request.status = new_status
    return_request.updated_at = datetime.utcnow()
    await db.flush()
    await db.refresh(return_request)
    return return_request


async def get_return(
    db: AsyncSession,
    return_id: str,
) -> ReturnRequest:
    """Retrieve a return request by ID.

    Args:
        db: Async database session.
        return_id: UUID of the return request.

    Returns:
        The ReturnRequest record.

    Raises:
        HTTPException: 404 if return request not found.
        HTTPException: 400 if return_id format is invalid.
    """
    try:
        return_uuid = uuid.UUID(return_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid return_id format. Must be a valid UUID.",
        )

    stmt = select(ReturnRequest).where(ReturnRequest.id == return_uuid)
    result = await db.execute(stmt)
    return_request = result.scalar_one_or_none()

    if return_request is None:
        raise HTTPException(
            status_code=404,
            detail=f"Return request with id '{return_id}' not found.",
        )

    return return_request


async def get_return_with_relations(
    db: AsyncSession,
    return_id: str,
) -> ReturnRequest:
    """Retrieve a return request by ID with eager-loaded relationships.

    Loads user and product relationships in a single query.

    Args:
        db: Async database session.
        return_id: UUID of the return request.

    Returns:
        The ReturnRequest record with loaded relationships.

    Raises:
        HTTPException: 404 if return request not found.
        HTTPException: 400 if return_id format is invalid.
    """
    try:
        return_uuid = uuid.UUID(return_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid return_id format. Must be a valid UUID.",
        )

    stmt = (
        select(ReturnRequest)
        .options(
            selectinload(ReturnRequest.user),
            selectinload(ReturnRequest.product),
        )
        .where(ReturnRequest.id == return_uuid)
    )
    result = await db.execute(stmt)
    return_request = result.scalar_one_or_none()

    if return_request is None:
        raise HTTPException(
            status_code=404,
            detail=f"Return request with id '{return_id}' not found.",
        )

    return return_request

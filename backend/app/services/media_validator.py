"""Media quality validation service using Gemini Vision.

Analyzes uploaded images and optional video for quality issues including
blur, lighting, exposure, visibility, coverage, and video stability.
Produces a composite quality score and actionable feedback.
"""

from app.schemas.media import MediaQualityResult, QualityIssue, QualityIssueType
from app.services.llama_client import analyze_batch, analyze_image


# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------

_IMAGE_QUALITY_PROMPT = """Analyze this product image for quality issues.
Check the following aspects:
1. blur: score 0-100 where 100 = completely blurry, 0 = perfectly sharp
2. lighting: score 0-100 where 100 = perfectly lit, 0 = no light
3. exposure: score 0-100 where 100 = perfectly exposed, 0 = severely over/underexposed
4. visibility: score 0-100 where 100 = product perfectly visible, 0 = not visible at all
5. multiple_products: boolean, true if more than one product is in the frame

Return ONLY valid JSON (no markdown):
{"blur": <int>, "lighting": <int>, "exposure": <int>, "visibility": <int>, "multiple_products": <bool>}"""

_COVERAGE_PROMPT = """Given these product images, determine if all important angles are covered.
Check for presence of: front view, back view, side views, and detail/close-up shots.

Return ONLY valid JSON (no markdown):
{"coverage_score": <int 0-100>, "missing_angles": [<list of missing angle names>]}"""

_VIDEO_QUALITY_PROMPT = """Analyze this video of a product return submission.
Check the following:
1. stability: score 0-100 where 100 = perfectly stable, 0 = extremely shaky
2. duration_sufficient: boolean, true if video is long enough to show the product adequately (at least 3 seconds of meaningful content)

Return ONLY valid JSON (no markdown):
{"stability": <int>, "duration_sufficient": <bool>}"""


# ---------------------------------------------------------------------------
# Severity Thresholds
# ---------------------------------------------------------------------------

_BLUR_HIGH_THRESHOLD = 50  # blur score > 50 means high severity
_LIGHTING_MEDIUM_THRESHOLD = 40  # lighting < 40 means medium severity
_EXPOSURE_LOW_THRESHOLD = 40  # exposure < 40 means low severity
_VISIBILITY_HIGH_THRESHOLD = 60  # visibility < 60 means high severity
_COVERAGE_MEDIUM_THRESHOLD = 60  # coverage < 60 means medium severity
_VIDEO_STABILITY_MEDIUM_THRESHOLD = 40  # stability < 40 means medium severity


# ---------------------------------------------------------------------------
# Action Generation
# ---------------------------------------------------------------------------

_ACTION_MAP: dict[QualityIssueType, str] = {
    QualityIssueType.blur: "Please retake the image with the camera held steady and ensure the product is in focus.",
    QualityIssueType.low_lighting: "Please retake the image in a well-lit environment or use flash.",
    QualityIssueType.overexposure: "Please retake the image avoiding direct bright light or flash overexposure.",
    QualityIssueType.product_not_visible: "Please retake the image ensuring the product is clearly visible and centered in the frame.",
    QualityIssueType.missing_angles: "Please provide additional images covering the missing angles of the product.",
    QualityIssueType.multiple_products: "Please retake the image with only the returned product in the frame.",
    QualityIssueType.shaky_video: "Please retake the video holding the camera steadily or using a stable surface.",
    QualityIssueType.insufficient_duration: "Please record a longer video (at least 5 seconds) showing the product from multiple angles.",
}


def _generate_action(issue: QualityIssue) -> str:
    """Generate an actionable instruction for a high-severity issue."""
    return _ACTION_MAP.get(issue.type, f"Please address the issue: {issue.description}")


# ---------------------------------------------------------------------------
# Quality Score Calculation
# ---------------------------------------------------------------------------


def calculate_quality_score(
    issues: list[QualityIssue],
    has_video: bool,
) -> int:
    """Calculate composite quality score from detected issues.

    Scoring algorithm:
        - Start at 100
        - Subtract 15 per high-severity issue
        - Subtract 8 per medium-severity issue
        - Subtract 3 per low-severity issue
        - Add +5 video bonus if video provided with no video-specific issues
        - Clamp to [0, 100]

    Args:
        issues: List of detected quality issues.
        has_video: Whether a video was provided.

    Returns:
        Integer quality score clamped to [0, 100].
    """
    score = 100

    video_issue_types = {QualityIssueType.shaky_video, QualityIssueType.insufficient_duration}
    has_video_issues = False

    for issue in issues:
        if issue.type in video_issue_types:
            has_video_issues = True

        if issue.severity == "high":
            score -= 15
        elif issue.severity == "medium":
            score -= 8
        elif issue.severity == "low":
            score -= 3

    # Video bonus: +5 if video provided and no video-specific issues
    if has_video and not has_video_issues:
        score += 5

    # Clamp to [0, 100]
    return max(0, min(100, score))


# ---------------------------------------------------------------------------
# Image Validation
# ---------------------------------------------------------------------------


async def _validate_single_image(
    image_data: bytes, image_name: str
) -> list[QualityIssue]:
    """Analyze a single image for quality issues using Gemini Vision.

    Args:
        image_data: Raw bytes of the image.
        image_name: Filename or identifier for the image.

    Returns:
        List of quality issues found in this image.
    """
    issues: list[QualityIssue] = []

    assessment = await analyze_image(image_data, _IMAGE_QUALITY_PROMPT)

    if isinstance(assessment, list) and len(assessment) > 0:
        assessment = assessment[0]

    # Parse assessment - handle both dict and primitive responses
    if not isinstance(assessment, dict):
        return issues

    blur = assessment.get("blur", 0)
    lighting = assessment.get("lighting", 100)
    exposure = assessment.get("exposure", 100)
    visibility = assessment.get("visibility", 100)
    multiple_products = assessment.get("multiple_products", False)

    # Check blur (high severity if blur score > threshold)
    if blur > _BLUR_HIGH_THRESHOLD:
        issues.append(
            QualityIssue(
                type=QualityIssueType.blur,
                severity="high",
                description="Image is too blurry to properly assess product condition",
                affected_media=image_name,
            )
        )

    # Check lighting (medium severity if lighting score < threshold)
    if lighting < _LIGHTING_MEDIUM_THRESHOLD:
        issues.append(
            QualityIssue(
                type=QualityIssueType.low_lighting,
                severity="medium",
                description="Insufficient lighting makes it difficult to assess product details",
                affected_media=image_name,
            )
        )

    # Check exposure (low severity if exposure score < threshold)
    if exposure < _EXPOSURE_LOW_THRESHOLD:
        issues.append(
            QualityIssue(
                type=QualityIssueType.overexposure,
                severity="low",
                description="Image has exposure issues affecting visibility",
                affected_media=image_name,
            )
        )

    # Check visibility (high severity if visibility score < threshold)
    if visibility < _VISIBILITY_HIGH_THRESHOLD:
        issues.append(
            QualityIssue(
                type=QualityIssueType.product_not_visible,
                severity="high",
                description="Product is not clearly visible in the image",
                affected_media=image_name,
            )
        )

    # Check multiple products (high severity)
    if multiple_products:
        issues.append(
            QualityIssue(
                type=QualityIssueType.multiple_products,
                severity="high",
                description="Multiple products detected in frame; only the returned product should be shown",
                affected_media=image_name,
            )
        )

    return issues


# ---------------------------------------------------------------------------
# Coverage Validation
# ---------------------------------------------------------------------------


async def _validate_coverage(images: list[bytes]) -> list[QualityIssue]:
    """Check that images cover all important product angles.

    Args:
        images: List of raw image bytes.

    Returns:
        List of coverage-related quality issues.
    """
    issues: list[QualityIssue] = []

    coverage = await analyze_batch(images, _COVERAGE_PROMPT)

    if isinstance(coverage, list) and len(coverage) > 0:
        coverage = coverage[0]

    if not isinstance(coverage, dict):
        return issues

    coverage_score = coverage.get("coverage_score", 100)
    missing_angles = coverage.get("missing_angles", [])

    if coverage_score < _COVERAGE_MEDIUM_THRESHOLD:
        missing_str = ", ".join(missing_angles) if missing_angles else "some angles"
        issues.append(
            QualityIssue(
                type=QualityIssueType.missing_angles,
                severity="medium",
                description=f"Missing important angles: {missing_str}",
                affected_media="all_images",
            )
        )

    return issues


# ---------------------------------------------------------------------------
# Video Validation
# ---------------------------------------------------------------------------


async def _validate_video(video_data: bytes) -> list[QualityIssue]:
    """Validate video stability and duration using Gemini Vision.

    Args:
        video_data: Raw bytes of the video.

    Returns:
        List of video-related quality issues.
    """
    issues: list[QualityIssue] = []

    assessment = await analyze_image(video_data, _VIDEO_QUALITY_PROMPT)

    if isinstance(assessment, list) and len(assessment) > 0:
        assessment = assessment[0]

    if not isinstance(assessment, dict):
        return issues

    stability = assessment.get("stability", 100)
    duration_sufficient = assessment.get("duration_sufficient", True)

    if stability < _VIDEO_STABILITY_MEDIUM_THRESHOLD:
        issues.append(
            QualityIssue(
                type=QualityIssueType.shaky_video,
                severity="medium",
                description="Video is too shaky to properly assess the product",
                affected_media="video",
            )
        )

    if not duration_sufficient:
        issues.append(
            QualityIssue(
                type=QualityIssueType.insufficient_duration,
                severity="medium",
                description="Video is too short to adequately show the product",
                affected_media="video",
            )
        )

    return issues


# ---------------------------------------------------------------------------
# Main Entry Point
# ---------------------------------------------------------------------------


async def validate_media_quality(
    images: list[bytes],
    video: bytes | None = None,
) -> MediaQualityResult:
    """Validate uploaded media quality using Gemini Vision.

    Analyzes each image for blur, lighting, exposure, visibility, and
    multiple-products-in-frame issues. Checks coverage across all images.
    Validates video stability and duration if provided.

    Args:
        images: List of raw image bytes (1-5 images).
        video: Optional raw video bytes.

    Returns:
        MediaQualityResult with quality score, validity, issues, and actions.
    """
    issues: list[QualityIssue] = []

    # Step 1: Validate each image individually
    for idx, image_data in enumerate(images):
        image_name = f"image_{idx + 1}"
        image_issues = await _validate_single_image(image_data, image_name)
        issues.extend(image_issues)

    # Step 2: Check coverage across all images
    coverage_issues = await _validate_coverage(images)
    issues.extend(coverage_issues)

    # Step 3: Validate video if provided
    if video is not None:
        video_issues = await _validate_video(video)
        issues.extend(video_issues)

    # Step 4: Calculate composite quality score
    quality_score = calculate_quality_score(issues, has_video=video is not None)

    # Step 5: Generate required actions for high-severity issues
    required_actions = [
        _generate_action(issue) for issue in issues if issue.severity == "high"
    ]

    return MediaQualityResult(
        valid=quality_score >= 70,
        quality_score=quality_score,
        issues=issues,
        required_actions=required_actions,
    )

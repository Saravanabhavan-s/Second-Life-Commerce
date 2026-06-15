"""Product condition grading service using Gemini Vision."""

from typing import Any
from app.schemas.grading import GradingResult, Defect
from app.services.llama_client import analyze_batch, analyze_image

_GRADING_PROMPT = """Analyze this returned product's condition and identify any defects.
Product Category: {category}
Stated Return Reason: "{return_reason}"

Analyze all images and video context provided.
Determine:
1. An overall product grade:
   - A: Excellent, like new, no visible defects, original packaging or equivalent.
   - B: Very good, minor cosmetic defects (light scratches, scuffs), fully functional.
   - C: Fair, moderate wear or defect (noticeable scratches, small dents, stains), functional or repairable.
   - D: Poor, major defects/damage, broken components, non-functional.
2. A confidence score between 0.0 and 1.0.
3. List of specific defects with their type, location, severity (minor, moderate, major), and description.
4. Refurbishment actions needed.
5. Estimated refurbishment cost in cents (integer, e.g. 1000 for $10.00). If no refurbishment is needed, output 0.

Return ONLY a JSON response in the following format (no markdown formatting, no other text):
{{
  "grade": "A" | "B" | "C" | "D",
  "confidence": <float 0.0 to 1.0>,
  "defects": [
    {{
      "type": "type of defect",
      "location": "where the defect is on the product",
      "severity": "minor" | "moderate" | "major",
      "description": "detailed description of the defect"
    }}
  ],
  "refurbishment_needed": ["list of actions, e.g. cleaning, repackaging, screen replacement"],
  "estimated_refurb_cost": <int, cost in cents>
}}"""


async def grade_product(
    images: list[bytes],
    video: bytes | None,
    category: str,
    return_reason: str,
) -> GradingResult:
    """Grade a returned product using Gemini Vision.

    Args:
        images: List of image files in bytes.
        video: Optional video file in bytes.
        category: Category of the product.
        return_reason: Stated reason for the return.

    Returns:
        GradingResult populated with AI findings.
    """
    prompt = _GRADING_PROMPT.format(category=category, return_reason=return_reason)

    # In case there are no images, fallback to analyze_image with dummy empty bytes
    if not images:
        if video:
            # If only video is present, analyze it as image_data (or fallback)
            raw_result = await analyze_image(video, prompt)
        else:
            raw_result = await analyze_image(b"", prompt)
    elif len(images) == 1:
        raw_result = await analyze_image(images[0], prompt)
    else:
        # If there's a video, we append its bytes to the images list for batch analysis.
        # Note: analyze_batch currently marks all files as image/jpeg. For the demo, this is sufficient.
        batch_media = list(images)
        if video is not None:
            batch_media.append(video)
        raw_result = await analyze_batch(batch_media, prompt)

    if isinstance(raw_result, list) and len(raw_result) > 0:
        raw_result = raw_result[0]

    if not isinstance(raw_result, dict):
        raw_result = {}

    # Build the GradingResult Pydantic schema
    raw_defects = raw_result.get("defects", [])
    if not isinstance(raw_defects, list):
        raw_defects = []

    defects = []
    for d in raw_defects:
        if not isinstance(d, dict):
            continue

        severity = str(d.get("severity", "minor")).strip().lower()
        if severity not in ("minor", "moderate", "major"):
            if "mod" in severity:
                severity = "moderate"
            elif "maj" in severity:
                severity = "major"
            else:
                severity = "minor"

        defects.append(
            Defect(
                type=d.get("type", "unknown"),
                location=d.get("location", "unknown"),
                severity=severity,
                description=d.get("description", ""),
            )
        )

    grade = raw_result.get("grade", "A")
    if grade not in ("A", "B", "C", "D"):
        grade = "A"

    confidence = raw_result.get("confidence", 1.0)
    # Clamp confidence
    confidence = max(0.0, min(1.0, float(confidence)))

    low_confidence_grade = confidence < 0.5

    return GradingResult(
        grade=grade,
        confidence=confidence,
        defects=defects,
        refurbishment_needed=raw_result.get("refurbishment_needed", []),
        estimated_refurb_cost=max(0, int(raw_result.get("estimated_refurb_cost", 0))),
        low_confidence_grade=low_confidence_grade,
    )

"""Circular Intelligence Engine (CIE) decision service."""

from app.schemas.cie import CIEDecision, CIEInput
from app.services.llama_client import generate_text
from app.services.sustainability import calculate_sustainability

# Grade multipliers for recovery value calculation
GRADE_MULTIPLIERS = {
    "A": 0.85,
    "B": 0.65,
    "C": 0.40,
    "D": 0.15,
}


def calculate_decision_confidence(
    ai_confidence: float,
    recovery_ratio: float,
    grade: str,
) -> int:
    """Calculate decision confidence score (0-100)."""
    # Scale AI grading confidence and blend with economic stability
    base = ai_confidence * 85.0
    economic_factor = max(0.0, min(1.0, recovery_ratio)) * 15.0
    return max(0, min(100, int(base + economic_factor)))


async def get_gemini_reasoning(input_data: CIEInput, decision: str) -> list[str]:
    """Use Gemini Text API to obtain a detailed circular path justification."""
    prompt = f"""Explain why the following Circular Commerce decision makes sense.
Product Category: {input_data.category}
Original Price: ${input_data.original_price / 100:.2f}
Grade: {input_data.grade} (AI grading confidence: {input_data.confidence:.2%})
Estimated Refurbishment Cost: ${input_data.estimated_refurb_cost / 100:.2f}

Circular Intelligence Decision: {decision}

Provide 2-3 logical bullet points explaining the decision. Focus on sustainability, economics, and product category specifics.
Return ONLY a JSON array of strings:
["point 1", "point 2", "point 3"]"""
    try:
        raw_reasoning = await generate_text(prompt)
        if isinstance(raw_reasoning, list):
            # Clean and filter non-empty strings
            cleaned = [str(item).strip() for item in raw_reasoning if str(item).strip()]
            if cleaned:
                return cleaned
    except Exception:
        # Fallback to rules reasoning on any failure
        pass

    return []


async def evaluate_circular_path(input_data: CIEInput) -> CIEDecision:
    """Evaluate circular path (RESELL, REFURBISH_RESELL, DONATE, RECYCLE)

    based on condition grade and recovery economics.

    Args:
        input_data: CIEInput details.

    Returns:
        CIEDecision details.
    """
    grade = input_data.grade
    original_price = input_data.original_price
    estimated_refurb_cost = input_data.estimated_refurb_cost

    # Step 1: Economic recovery calculation
    multiplier = GRADE_MULTIPLIERS.get(grade, 0.10)
    base_recovery = original_price * multiplier
    net_recovery = base_recovery - estimated_refurb_cost
    recovery_ratio = net_recovery / original_price if original_price > 0 else 0.0

    reasoning = []

    # Step 2: Apply decision rules in priority order
    if grade == "A" and input_data.confidence >= 0.85:
        decision = "RESELL"
        reasoning.append("Product is in excellent condition with high visual grading confidence.")
        reasoning.append(f"Resell yields high recovery value of {multiplier:.0%} with no refurbishment required.")

    elif grade in ("A", "B") and recovery_ratio > 0.4:
        decision = "REFURBISH_RESELL"
        reasoning.append(f"Grade {grade} condition is suitable for resale after minor refurbishment.")
        reasoning.append(
            f"Refurbishment cost of ${estimated_refurb_cost/100:.2f} is economically justified by a recovery ratio of {recovery_ratio:.1%}."
        )

    elif grade == "C" and recovery_ratio > 0.2:
        decision = "REFURBISH_RESELL"
        reasoning.append("Product shows moderate wear but refurbishment remains economically viable.")
        reasoning.append(
            f"Refurbishment cost (${estimated_refurb_cost/100:.2f}) leaves a positive recovery margin (ratio: {recovery_ratio:.1%})."
        )

    elif grade in ("C", "D") and recovery_ratio <= 0.2:
        if grade == "C":
            decision = "DONATE"
            reasoning.append("Product has moderate damage; repair costs make commercial resale unprofitable.")
            reasoning.append("Donating the item extends its life cycle and benefits local community organizations.")
        else:
            decision = "RECYCLE"
            reasoning.append("Product is heavily damaged or non-functional beyond repair.")
            reasoning.append("Eco-friendly material recycling diverts electronic and textile waste from landfills.")
    else:
        # Fallback default decision
        decision = "DONATE"
        reasoning.append("Recovery margin is insufficient for commercial processing; item allocated for donation.")

    # Step 3: Enhance reasoning using Gemini
    gemini_reasons = await get_gemini_reasoning(input_data, decision)
    if gemini_reasons:
        reasoning.extend(gemini_reasons)

    # Step 4: Calculate sustainability metrics
    sustainability = calculate_sustainability(
        decision=decision,
        category=input_data.category.value,
        original_price=original_price,
    )

    # Step 5: Calculate confidence
    decision_confidence = calculate_decision_confidence(
        ai_confidence=input_data.confidence,
        recovery_ratio=recovery_ratio,
        grade=grade,
    )

    return CIEDecision(
        decision=decision,
        confidence=decision_confidence,
        reasoning=reasoning,
        expected_recovery=max(0, int(net_recovery)),
        co2_saved=sustainability.co2_saved,
        sustainability_impact=sustainability,
    )

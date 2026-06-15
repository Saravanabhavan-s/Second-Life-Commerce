"""Property-based tests for Second Life Commerce logic."""

import hypothesis.strategies as st
from hypothesis import given
import pytest
from unittest.mock import patch, AsyncMock

@pytest.fixture(autouse=True)
def mock_gemini():
    with patch("app.services.cie_engine.generate_text", new_callable=AsyncMock) as mock_text:
        mock_text.return_value = ["CIE reasoning point 1", "CIE reasoning point 2"]
        yield

# Imports for services to test
from app.schemas.media import QualityIssue, QualityIssueType
from app.services.media_validator import calculate_quality_score
from app.services.cie_engine import calculate_decision_confidence, evaluate_circular_path
from app.schemas.cie import CIEInput, ProductCategory
from app.services.sustainability import calculate_sustainability
from app.services.passport_generator import calculate_trust_score
from app.services.nbo_matcher import calculate_budget_score, cosine_similarity
from app.services.pipeline import validate_transition
from app.schemas.returns import ReturnStatus

# ---------------------------------------------------------------------------
# 1. Quality Score Bounds and Formula
# ---------------------------------------------------------------------------

@given(
    issues=st.lists(
        st.builds(
            QualityIssue,
            type=st.sampled_from(list(QualityIssueType)),
            severity=st.sampled_from(["low", "medium", "high"]),
            description=st.just("Test issue"),
            affected_media=st.sampled_from(["image_1", "video"])
        )
    ),
    has_video=st.booleans()
)
def test_property_quality_score_bounds(issues, has_video):
    """Property 2: Quality score is always between 0 and 100."""
    score = calculate_quality_score(issues, has_video)
    assert 0 <= score <= 100


@given(
    issues=st.lists(
        st.builds(
            QualityIssue,
            type=st.sampled_from([QualityIssueType.blur, QualityIssueType.product_not_visible]),
            severity=st.just("high"),
            description=st.just("High issue"),
            affected_media=st.just("image_1")
        ),
        min_size=1,
        max_size=10
    )
)
def test_property_quality_score_monotonic_decrease(issues):
    """Property 2: Adding high-severity issues strictly decreases or keeps the score at 0."""
    score_with_n = calculate_quality_score(issues, has_video=False)
    score_with_n_plus_1 = calculate_quality_score(issues + [
        QualityIssue(
            type=QualityIssueType.blur,
            severity="high",
            description="Another high issue",
            affected_media="image_2"
        )
    ], has_video=False)
    
    assert score_with_n_plus_1 <= score_with_n
    if score_with_n > 0:
        assert score_with_n_plus_1 < score_with_n or score_with_n_plus_1 == 0


# ---------------------------------------------------------------------------
# 2. CIE Decision Rules, Output Bounds and Invariants
# ---------------------------------------------------------------------------

@given(
    grade=st.sampled_from(["A", "B", "C", "D"]),
    confidence=st.floats(min_value=0.0, max_value=1.0),
    category=st.sampled_from(list(ProductCategory)),
    original_price=st.integers(min_value=100, max_value=1000000), # $1 to $10000
    estimated_refurb_cost=st.integers(min_value=0, max_value=1000000)
)
@pytest.mark.asyncio
async def test_property_cie_decision_invariants(grade, confidence, category, original_price, estimated_refurb_cost):
    """Property 8: CIE expected recovery is non-negative and <= original price."""
    cie_input = CIEInput(
        grade=grade,
        confidence=confidence,
        category=category,
        original_price=original_price,
        estimated_refurb_cost=estimated_refurb_cost
    )
    # mock get_gemini_reasoning and get_sustainability to avoid actual Gemini API call
    result = await evaluate_circular_path(cie_input)
    
    assert result.decision in ("RESELL", "REFURBISH_RESELL", "DONATE", "RECYCLE")
    assert 0 <= result.confidence <= 100
    assert 0 <= result.expected_recovery <= original_price
    assert len(result.reasoning) >= 1
    assert result.co2_saved >= 0
    assert result.sustainability_impact.water_saved >= 0
    assert result.sustainability_impact.waste_diverted >= 0
    assert 0 <= result.sustainability_impact.circularity_score <= 100


# ---------------------------------------------------------------------------
# 3. Circularity Score Ordering
# ---------------------------------------------------------------------------

def test_property_circularity_score_ordering():
    """Property 9: Circularity score is RESELL (highest) > REFURBISH_RESELL > DONATE > RECYCLE (lowest)."""
    resell = calculate_sustainability("RESELL", "electronics", 10000).circularity_score
    refurb = calculate_sustainability("REFURBISH_RESELL", "electronics", 10000).circularity_score
    donate = calculate_sustainability("DONATE", "electronics", 10000).circularity_score
    recycle = calculate_sustainability("RECYCLE", "electronics", 10000).circularity_score

    assert resell > refurb > donate > recycle


# ---------------------------------------------------------------------------
# 4. Trust Score Composition
# ---------------------------------------------------------------------------

@given(
    cond_conf=st.floats(0.0, 1.0),
    refurb_qual=st.floats(0.0, 1.0),
    cat_rel=st.floats(0.0, 1.0),
    ai_conf=st.floats(0.0, 1.0)
)
def test_property_trust_score_composition(cond_conf, refurb_qual, cat_rel, ai_conf):
    """Property 10: Trust score breakdown components sum to total and is bounded [0, 100]."""
    breakdown = calculate_trust_score(cond_conf, refurb_qual, cat_rel, ai_conf)
    
    assert 0 <= breakdown.total <= 100
    computed = (
        breakdown.condition_confidence
        + breakdown.refurbishment_quality
        + breakdown.category_reliability
        + breakdown.ai_confidence
    )
    assert abs(breakdown.total - computed) < 0.2


# ---------------------------------------------------------------------------
# 5. Budget Score Piecewise Function
# ---------------------------------------------------------------------------

@given(
    price=st.integers(min_value=1, max_value=1000000),
    min_max=st.tuples(
        st.integers(min_value=1, max_value=500000),
        st.integers(min_value=1, max_value=500000)
    ).map(lambda x: sorted(x))
)
def test_property_budget_score_piecewise(price, min_max):
    """Property 12: Budget score satisfies all piecewise conditions."""
    budget_min, budget_max = min_max
    score = calculate_budget_score(price, budget_min, budget_max)
    
    assert 0.0 <= score <= 1.0
    if price < budget_min:
        assert score == 0.8
    elif price <= budget_max:
        assert score == 1.0
    elif price > budget_max * 1.2:
        assert score == 0.0
    else:
        # linear decay region
        assert 0.0 <= score <= 1.0


# ---------------------------------------------------------------------------
# 6. State Machine Transitions
# ---------------------------------------------------------------------------

@given(
    current=st.sampled_from(list(ReturnStatus)),
    target=st.sampled_from(list(ReturnStatus))
)
def test_property_pipeline_state_machine(current, target):
    """Property 14: Pipeline state machine validates transitions correctly."""
    is_valid = validate_transition(current.value, target.value)
    
    # Check a few specific rules
    if current == ReturnStatus.submitted:
        assert is_valid == (target == ReturnStatus.validating_media)
    elif current == ReturnStatus.completed:
        # completed is terminal
        assert not is_valid

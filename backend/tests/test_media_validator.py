"""Tests for the media quality validation service."""

from unittest.mock import AsyncMock, patch

import pytest

from app.schemas.media import MediaQualityResult, QualityIssue, QualityIssueType
from app.services.media_validator import (
    calculate_quality_score,
    validate_media_quality,
)


# ---------------------------------------------------------------------------
# calculate_quality_score tests
# ---------------------------------------------------------------------------


class TestCalculateQualityScore:
    def test_no_issues_no_video(self):
        """Score is 100 when no issues and no video."""
        score = calculate_quality_score([], has_video=False)
        assert score == 100

    def test_no_issues_with_video(self):
        """Score is 100 (clamped) when no issues and video bonus applies."""
        score = calculate_quality_score([], has_video=True)
        assert score == 100  # 105 clamped to 100

    def test_high_severity_deduction(self):
        """Each high-severity issue subtracts 15 points."""
        issues = [
            QualityIssue(
                type=QualityIssueType.blur,
                severity="high",
                description="Blurry",
                affected_media="image_1",
            )
        ]
        score = calculate_quality_score(issues, has_video=False)
        assert score == 85

    def test_medium_severity_deduction(self):
        """Each medium-severity issue subtracts 8 points."""
        issues = [
            QualityIssue(
                type=QualityIssueType.low_lighting,
                severity="medium",
                description="Dark",
                affected_media="image_1",
            )
        ]
        score = calculate_quality_score(issues, has_video=False)
        assert score == 92

    def test_low_severity_deduction(self):
        """Each low-severity issue subtracts 3 points."""
        issues = [
            QualityIssue(
                type=QualityIssueType.overexposure,
                severity="low",
                description="Slightly overexposed",
                affected_media="image_1",
            )
        ]
        score = calculate_quality_score(issues, has_video=False)
        assert score == 97

    def test_multiple_issues_combined(self):
        """Multiple issues accumulate deductions."""
        issues = [
            QualityIssue(
                type=QualityIssueType.blur,
                severity="high",
                description="Blurry",
                affected_media="image_1",
            ),
            QualityIssue(
                type=QualityIssueType.low_lighting,
                severity="medium",
                description="Dark",
                affected_media="image_2",
            ),
            QualityIssue(
                type=QualityIssueType.overexposure,
                severity="low",
                description="Overexposed",
                affected_media="image_3",
            ),
        ]
        # 100 - 15 - 8 - 3 = 74
        score = calculate_quality_score(issues, has_video=False)
        assert score == 74

    def test_video_bonus_when_no_video_issues(self):
        """Video bonus of +5 applies when video has no issues."""
        issues = [
            QualityIssue(
                type=QualityIssueType.blur,
                severity="high",
                description="Blurry",
                affected_media="image_1",
            ),
        ]
        # 100 - 15 + 5 = 90
        score = calculate_quality_score(issues, has_video=True)
        assert score == 90

    def test_no_video_bonus_when_video_has_issues(self):
        """Video bonus does not apply when video has issues."""
        issues = [
            QualityIssue(
                type=QualityIssueType.shaky_video,
                severity="medium",
                description="Shaky",
                affected_media="video",
            ),
        ]
        # 100 - 8 = 92 (no +5 bonus because video has issues)
        score = calculate_quality_score(issues, has_video=True)
        assert score == 92

    def test_score_clamped_to_zero(self):
        """Score cannot go below 0."""
        issues = [
            QualityIssue(
                type=QualityIssueType.blur,
                severity="high",
                description="Blurry",
                affected_media=f"image_{i}",
            )
            for i in range(10)  # 10 * 15 = 150 deduction
        ]
        score = calculate_quality_score(issues, has_video=False)
        assert score == 0

    def test_score_clamped_to_100(self):
        """Score cannot exceed 100 even with video bonus."""
        score = calculate_quality_score([], has_video=True)
        assert score == 100


# ---------------------------------------------------------------------------
# validate_media_quality integration tests (with mocked Gemini)
# ---------------------------------------------------------------------------


class TestValidateMediaQuality:
    @pytest.mark.asyncio
    @patch("app.services.media_validator.analyze_image")
    @patch("app.services.media_validator.analyze_batch")
    async def test_valid_media_all_good(self, mock_batch, mock_image):
        """All images pass quality checks and coverage is good."""
        mock_image.return_value = {
            "blur": 10,
            "lighting": 80,
            "exposure": 85,
            "visibility": 90,
            "multiple_products": False,
        }
        mock_batch.return_value = {
            "coverage_score": 80,
            "missing_angles": [],
        }

        result = await validate_media_quality(
            images=[b"fake_image_1", b"fake_image_2"]
        )

        assert isinstance(result, MediaQualityResult)
        assert result.valid is True
        assert result.quality_score == 100
        assert result.issues == []
        assert result.required_actions == []

    @pytest.mark.asyncio
    @patch("app.services.media_validator.analyze_image")
    @patch("app.services.media_validator.analyze_batch")
    async def test_blurry_image_detected(self, mock_batch, mock_image):
        """A blurry image triggers a high-severity issue."""
        mock_image.return_value = {
            "blur": 70,  # > 50 threshold
            "lighting": 80,
            "exposure": 85,
            "visibility": 90,
            "multiple_products": False,
        }
        mock_batch.return_value = {
            "coverage_score": 80,
            "missing_angles": [],
        }

        result = await validate_media_quality(images=[b"blurry_image"])

        assert result.quality_score == 85  # 100 - 15
        assert result.valid is True
        assert len(result.issues) == 1
        assert result.issues[0].type == QualityIssueType.blur
        assert result.issues[0].severity == "high"
        assert len(result.required_actions) == 1

    @pytest.mark.asyncio
    @patch("app.services.media_validator.analyze_image")
    @patch("app.services.media_validator.analyze_batch")
    async def test_multiple_issues_below_threshold(self, mock_batch, mock_image):
        """Multiple issues can push score below 70 (invalid)."""
        mock_image.return_value = {
            "blur": 70,
            "lighting": 30,
            "exposure": 30,
            "visibility": 50,
            "multiple_products": False,
        }
        mock_batch.return_value = {
            "coverage_score": 40,
            "missing_angles": ["back", "sides"],
        }

        result = await validate_media_quality(images=[b"bad_image"])

        # Issues: blur(high -15) + lighting(medium -8) + exposure(low -3) + visibility(high -15) + coverage(medium -8)
        # 100 - 15 - 8 - 3 - 15 - 8 = 51
        assert result.quality_score == 51
        assert result.valid is False
        assert len(result.required_actions) >= 1  # At least high-severity actions

    @pytest.mark.asyncio
    @patch("app.services.media_validator.analyze_image")
    @patch("app.services.media_validator.analyze_batch")
    async def test_video_bonus_applies(self, mock_batch, mock_image):
        """Video bonus applies when video has no issues."""
        # Set up for images (1 high-severity issue)
        mock_image.side_effect = [
            {  # Image analysis
                "blur": 60,
                "lighting": 80,
                "exposure": 85,
                "visibility": 90,
                "multiple_products": False,
            },
            {  # Video analysis
                "stability": 80,
                "duration_sufficient": True,
            },
        ]
        mock_batch.return_value = {
            "coverage_score": 80,
            "missing_angles": [],
        }

        result = await validate_media_quality(
            images=[b"image_data"], video=b"video_data"
        )

        # 100 - 15 (blur) + 5 (video bonus) = 90
        assert result.quality_score == 90
        assert result.valid is True

    @pytest.mark.asyncio
    @patch("app.services.media_validator.analyze_image")
    @patch("app.services.media_validator.analyze_batch")
    async def test_video_issues_no_bonus(self, mock_batch, mock_image):
        """No video bonus when video has stability issues."""
        mock_image.side_effect = [
            {  # Image analysis
                "blur": 10,
                "lighting": 80,
                "exposure": 85,
                "visibility": 90,
                "multiple_products": False,
            },
            {  # Video analysis (shaky)
                "stability": 20,
                "duration_sufficient": True,
            },
        ]
        mock_batch.return_value = {
            "coverage_score": 80,
            "missing_angles": [],
        }

        result = await validate_media_quality(
            images=[b"image_data"], video=b"video_data"
        )

        # 100 - 8 (shaky video medium) = 92, no bonus
        assert result.quality_score == 92
        assert result.valid is True
        assert any(i.type == QualityIssueType.shaky_video for i in result.issues)

    @pytest.mark.asyncio
    @patch("app.services.media_validator.analyze_image")
    @patch("app.services.media_validator.analyze_batch")
    async def test_required_actions_only_for_high_severity(self, mock_batch, mock_image):
        """Required actions are only generated for high-severity issues."""
        mock_image.return_value = {
            "blur": 10,
            "lighting": 30,  # medium severity
            "exposure": 85,
            "visibility": 90,
            "multiple_products": False,
        }
        mock_batch.return_value = {
            "coverage_score": 40,  # medium severity
            "missing_angles": ["back"],
        }

        result = await validate_media_quality(images=[b"image_data"])

        # 2 medium issues but no high issues
        assert len(result.issues) == 2
        assert result.required_actions == []  # No high-severity means no required actions

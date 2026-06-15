"""Unit tests for the Llama OpenRouter client wrapper."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.llama_client import (
    LlamaAPIError,
    LlamaRetryExhaustedError,
    _parse_json_response,
    _retry_with_backoff,
    analyze_batch,
    analyze_image,
    generate_embedding,
    generate_text,
)


# ---------------------------------------------------------------------------
# Tests for _parse_json_response
# ---------------------------------------------------------------------------


class TestParseJsonResponse:
    """Tests for JSON parsing from Llama responses."""

    def test_plain_json(self):
        """Parses plain JSON string correctly."""
        raw = '{"grade": "A", "confidence": 0.95}'
        result = _parse_json_response(raw)
        assert result == {"grade": "A", "confidence": 0.95}

    def test_json_in_code_block(self):
        """Strips ```json ... ``` wrapper and parses."""
        raw = '```json\n{"grade": "B", "defects": []}\n```'
        result = _parse_json_response(raw)
        assert result == {"grade": "B", "defects": []}

    def test_json_in_plain_code_block(self):
        """Strips ``` ... ``` wrapper without language tag."""
        raw = '```\n{"score": 85}\n```'
        result = _parse_json_response(raw)
        assert result == {"score": 85}

    def test_json_with_whitespace(self):
        """Handles leading/trailing whitespace."""
        raw = '  \n  {"key": "value"}  \n  '
        result = _parse_json_response(raw)
        assert result == {"key": "value"}

    def test_json_array(self):
        """Parses JSON arrays."""
        raw = '[1, 2, 3]'
        result = _parse_json_response(raw)
        assert result == [1, 2, 3]

    def test_invalid_json_fallback_extraction(self):
        """Strips leading/trailing conversational text and extracts JSON block."""
        raw = 'Sure, here is your analysis:\n{"score": 90}\nHope this helps!'
        result = _parse_json_response(raw)
        assert result == {"score": 90}

    def test_invalid_json_raises_error(self):
        """Raises LlamaAPIError on invalid JSON."""
        with pytest.raises(LlamaAPIError, match="Failed to parse JSON"):
            _parse_json_response("not valid json {{{")


# ---------------------------------------------------------------------------
# Tests for retry logic
# ---------------------------------------------------------------------------


class TestRetryLogic:
    """Tests for exponential backoff retry behavior."""

    @pytest.mark.asyncio
    async def test_succeeds_on_first_attempt(self):
        """Returns result when first call succeeds."""
        mock_response = '{"result": "ok"}'
        
        with patch("app.services.llama_client._post_openrouter", new_callable=AsyncMock, return_value=mock_response):
            result = await generate_text("test prompt")

        assert result == {"result": "ok"}


# ---------------------------------------------------------------------------
# Tests for Llama path
# ---------------------------------------------------------------------------


class TestLlamaClient:
    """Tests for Llama API client operations."""

    @pytest.mark.asyncio
    async def test_analyze_image_llama(self):
        """Successfully calls OpenRouter path for image analysis."""
        mock_response = '{"quality": 95}'
        
        with patch("app.services.llama_client._post_openrouter", new_callable=AsyncMock, return_value=mock_response) as mock_post:
            result = await analyze_image(b"fake_image", "Analyze quality")
            
        assert result == {"quality": 95}
        mock_post.assert_called_once()
        payload = mock_post.call_args[0][0]
        assert payload["model"] == "meta-llama/llama-3.2-11b-vision-instruct"
        assert payload["messages"][0]["role"] == "user"
        assert payload["messages"][0]["content"][0]["text"] == "Analyze quality"
        assert payload["response_format"] == {"type": "json_object"}

    @pytest.mark.asyncio
    async def test_analyze_batch_llama(self):
        """Successfully calls OpenRouter path for batch image analysis."""
        mock_response = '{"grading": "A"}'
        
        with patch("app.services.llama_client._post_openrouter", new_callable=AsyncMock, return_value=mock_response) as mock_post:
            result = await analyze_batch([b"fake_image1", b"fake_image2"], "Analyze grading")
            
        assert result == {"grading": "A"}
        mock_post.assert_called_once()
        payload = mock_post.call_args[0][0]
        assert len(payload["messages"][0]["content"]) == 3 # 1 prompt + 2 images
        assert payload["response_format"] == {"type": "json_object"}

    @pytest.mark.asyncio
    async def test_generate_text_llama(self):
        """Successfully calls OpenRouter path for text generation."""
        mock_response = '{"result": "generated"}'
        
        with patch("app.services.llama_client._post_openrouter", new_callable=AsyncMock, return_value=mock_response) as mock_post:
            result = await generate_text("prompt text")
            
        assert result == {"result": "generated"}
        mock_post.assert_called_once()
        payload = mock_post.call_args[0][0]
        assert payload["messages"][0]["content"] == "prompt text"
        assert payload["response_format"] == {"type": "json_object"}

    @pytest.mark.asyncio
    async def test_generate_embedding_llama(self):
        """Generates deterministic mock embedding under Llama path."""
        result1 = await generate_embedding("some text")
        result2 = await generate_embedding("some text")
        result3 = await generate_embedding("different text")
            
        assert len(result1) == 768
        assert result1 == result2
        assert result1 != result3


# ---------------------------------------------------------------------------
# Tests for custom exceptions
# ---------------------------------------------------------------------------


class TestCustomExceptions:
    """Tests for custom exception classes."""

    def test_llama_api_error_attributes(self):
        """LlamaAPIError stores message and status_code."""
        err = LlamaAPIError("Something failed", status_code=429)
        assert err.message == "Something failed"
        assert err.status_code == 429
        assert str(err) == "Something failed"

    def test_llama_retry_exhausted_error_attributes(self):
        """LlamaRetryExhaustedError stores attempts and last_error."""
        original = TimeoutError("timed out")
        err = LlamaRetryExhaustedError(
            message="All retries failed",
            attempts=3,
            last_error=original,
        )
        assert err.message == "All retries failed"
        assert err.attempts == 3
        assert err.last_error is original
        assert isinstance(err, LlamaAPIError)

"""Llama Vision and Text API client wrapper using OpenRouter.

Provides async wrappers for Meta Llama 3.2 Vision (vision/text) via OpenRouter.
"""

import asyncio
import base64
import hashlib
import json
import random
import re
from typing import Any

import httpx

# ---------------------------------------------------------------------------
# Custom Exceptions
# ---------------------------------------------------------------------------


class LlamaAPIError(Exception):
    """Raised when the Llama/OpenRouter API returns an error."""

    def __init__(self, message: str, status_code: int | None = None):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class LlamaRetryExhaustedError(LlamaAPIError):
    """Raised when all retry attempts have been exhausted."""

    def __init__(self, message: str, attempts: int, last_error: Exception | None = None):
        self.attempts = attempts
        self.last_error = last_error
        super().__init__(message, getattr(last_error, "status_code", None) if last_error else None)


# Aliases for backward compatibility
GeminiAPIError = LlamaAPIError
GeminiRetryExhaustedError = LlamaRetryExhaustedError

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

_MAX_RETRIES = 2
_BACKOFF_DELAYS = [1.0, 4.0]  # seconds: first retry after 1s, second after 4s

_OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
_OPENROUTER_MODEL = "meta-llama/llama-3.2-11b-vision-instruct"

# Errors that are worth retrying (transient)
_RETRYABLE_EXCEPTIONS = (
    httpx.ConnectError,
    httpx.ConnectTimeout,
    httpx.ReadTimeout,
    httpx.WriteTimeout,
    httpx.HTTPStatusError,
    TimeoutError,
    ConnectionError,
)


# ---------------------------------------------------------------------------
# Internal Helpers
# ---------------------------------------------------------------------------


def _parse_json_response(text: str) -> Any:
    """Parse JSON from a response, handling markdown code blocks and raw text prefixes."""
    cleaned = text.strip()

    # Remove markdown code block wrappers (```json ... ``` or ``` ... ```)
    code_block_pattern = r"^```(?:json)?\s*\n?(.*?)\n?\s*```$"
    match = re.match(code_block_pattern, cleaned, re.DOTALL)
    if match:
        cleaned = match.group(1).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        # Fallback: search for first '{' and last '}' to extract JSON block
        start_idx = cleaned.find("{")
        end_idx = cleaned.rfind("}")
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            try:
                return json.loads(cleaned[start_idx : end_idx + 1])
            except json.JSONDecodeError:
                pass
        
        # If it is a list
        start_idx = cleaned.find("[")
        end_idx = cleaned.rfind("]")
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            try:
                return json.loads(cleaned[start_idx : end_idx + 1])
            except json.JSONDecodeError:
                pass

        raise LlamaAPIError(
            f"Failed to parse JSON response: {e}. Raw text: {text[:200]}"
        )


async def _post_openrouter(payload: dict) -> str:
    """Send payload to OpenRouter API."""
    from app.config import settings
    headers = {
        "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:3000",
        "X-Title": "Second Life Commerce",
    }
    
    async with httpx.AsyncClient(timeout=45.0) as client:
        try:
            response = await client.post(_OPENROUTER_URL, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
            if "choices" not in data or not data["choices"]:
                raise LlamaAPIError(f"OpenRouter returned empty choices: {data}")
            return data["choices"][0]["message"]["content"]
        except httpx.HTTPStatusError as e:
            status_code = e.response.status_code
            detail = ""
            try:
                detail = e.response.text
            except Exception:
                pass
            raise LlamaAPIError(f"OpenRouter API returned HTTP {status_code}: {detail}", status_code=status_code)
        except httpx.RequestError as e:
            raise LlamaAPIError(f"HTTP request to OpenRouter failed: {e}")


async def _retry_with_backoff(coro_factory, description: str = "API call"):
    """Execute an async operation with exponential backoff retry."""
    last_error: Exception | None = None

    for attempt in range(_MAX_RETRIES + 1):  # initial + 2 retries = 3 attempts total
        try:
            return await coro_factory()
        except _RETRYABLE_EXCEPTIONS as e:
            last_error = e
            
            # For HTTP status errors, only retry transient codes
            if isinstance(e, httpx.HTTPStatusError):
                status_code = e.response.status_code
                if status_code not in (429, 500, 502, 503, 504):
                    raise LlamaAPIError(f"{description} failed with HTTP {status_code}", status_code=status_code)

            if attempt < _MAX_RETRIES:
                delay = _BACKOFF_DELAYS[attempt]
                await asyncio.sleep(delay)
            else:
                raise LlamaRetryExhaustedError(
                    message=f"{description} failed after {_MAX_RETRIES + 1} attempts: {e}",
                    attempts=_MAX_RETRIES + 1,
                    last_error=e,
                )
        except LlamaAPIError as e:
            # Propagate custom API errors directly if not retryable
            last_error = e
            is_transient = e.status_code in (429, 500, 502, 503, 504) or e.status_code is None
            if is_transient and attempt < _MAX_RETRIES:
                delay = _BACKOFF_DELAYS[attempt]
                await asyncio.sleep(delay)
            else:
                if attempt >= _MAX_RETRIES:
                    raise LlamaRetryExhaustedError(
                        message=f"{description} failed after {_MAX_RETRIES + 1} attempts: {e.message}",
                        attempts=_MAX_RETRIES + 1,
                        last_error=e,
                    )
                else:
                    raise e
        except Exception as e:
            raise LlamaAPIError(
                message=f"{description} encountered unexpected error: {e}"
            )

    raise LlamaRetryExhaustedError(
        message=f"{description} failed after {_MAX_RETRIES + 1} attempts",
        attempts=_MAX_RETRIES + 1,
        last_error=last_error,
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


async def analyze_image(image_data: bytes, prompt: str) -> Any:
    """Analyze a single image using Llama via OpenRouter and return parsed JSON."""
    content = [{"type": "text", "text": prompt}]
    if image_data:
        base64_image = base64.b64encode(image_data).decode("utf-8")
        image_url = f"data:image/jpeg;base64,{base64_image}"
        content.append({
            "type": "image_url",
            "image_url": {"url": image_url}
        })

    payload = {
        "model": _OPENROUTER_MODEL,
        "messages": [
            {
                "role": "user",
                "content": content
            }
        ],
        "response_format": {"type": "json_object"}
    }

    async def _call():
        text = await _post_openrouter(payload)
        return _parse_json_response(text)

    return await _retry_with_backoff(_call, description="analyze_image")


async def analyze_batch(images: list[bytes], prompt: str) -> Any:
    """Analyze multiple images using Llama via OpenRouter and return parsed JSON."""
    content_parts = [{"type": "text", "text": prompt}]
    for img_data in images:
        if not img_data:
            continue
        base64_image = base64.b64encode(img_data).decode("utf-8")
        content_parts.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
        })

    payload = {
        "model": _OPENROUTER_MODEL,
        "messages": [
            {
                "role": "user",
                "content": content_parts
            }
        ],
        "response_format": {"type": "json_object"}
    }

    async def _call():
        text = await _post_openrouter(payload)
        return _parse_json_response(text)

    return await _retry_with_backoff(_call, description="analyze_batch")


async def generate_text(prompt: str) -> Any:
    """Generate text using Llama via OpenRouter and return parsed JSON."""
    payload = {
        "model": _OPENROUTER_MODEL,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "response_format": {"type": "json_object"}
    }

    async def _call():
        text = await _post_openrouter(payload)
        return _parse_json_response(text)

    return await _retry_with_backoff(_call, description="generate_text")


async def generate_embedding(text: str) -> list[float]:
    """Generate a deterministic mock embedding vector of dimension 768 for the given text."""
    seed_bytes = hashlib.sha256(text.encode("utf-8")).digest()
    seed_int = int.from_bytes(seed_bytes, byteorder="big")
    rng = random.Random(seed_int)
    return [rng.uniform(-0.1, 0.1) for _ in range(768)]

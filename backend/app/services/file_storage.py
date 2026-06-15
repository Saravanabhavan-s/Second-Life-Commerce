"""File storage utility for managing uploaded media files.

Handles saving and retrieving uploaded files with validation for file types and sizes.
Storage path structure: /uploads/{return_id}/{filename}

Requirements: 9.2, 1.4, 1.5
"""

import os
import uuid
from pathlib import Path

import aiofiles
from fastapi import UploadFile

# Base upload directory (relative to backend root)
UPLOAD_DIR = Path("uploads")

# Allowed file types and their corresponding MIME types
ALLOWED_IMAGE_TYPES: dict[str, list[str]] = {
    ".jpg": ["image/jpeg"],
    ".jpeg": ["image/jpeg"],
    ".png": ["image/png"],
    ".webp": ["image/webp"],
}

ALLOWED_VIDEO_TYPES: dict[str, list[str]] = {
    ".mp4": ["video/mp4"],
    ".webm": ["video/webm"],
}

# File size limits in bytes
MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10MB
MAX_VIDEO_SIZE = 100 * 1024 * 1024  # 100MB


class FileStorageError(Exception):
    """Base exception for file storage errors."""

    pass


class InvalidFileTypeError(FileStorageError):
    """Raised when a file has an unsupported type."""

    def __init__(self, filename: str, allowed_types: list[str]):
        self.filename = filename
        self.allowed_types = allowed_types
        super().__init__(
            f"File '{filename}' has an unsupported type. "
            f"Allowed types: {', '.join(allowed_types)}"
        )


class FileSizeExceededError(FileStorageError):
    """Raised when a file exceeds the maximum allowed size."""

    def __init__(self, filename: str, max_size_mb: int):
        self.filename = filename
        self.max_size_mb = max_size_mb
        super().__init__(
            f"File '{filename}' exceeds the maximum allowed size of {max_size_mb}MB."
        )


def ensure_upload_directory() -> None:
    """Create the /uploads/ directory if it does not exist.

    Should be called at application startup.
    """
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _get_file_extension(filename: str) -> str:
    """Extract the lowercase file extension from a filename."""
    return Path(filename).suffix.lower()


def _is_valid_image_type(filename: str, content_type: str | None) -> bool:
    """Check if a file is a valid image type based on extension and content type."""
    ext = _get_file_extension(filename)
    if ext not in ALLOWED_IMAGE_TYPES:
        return False
    if content_type:
        return content_type in ALLOWED_IMAGE_TYPES[ext]
    return True


def _is_valid_video_type(filename: str, content_type: str | None) -> bool:
    """Check if a file is a valid video type based on extension and content type."""
    ext = _get_file_extension(filename)
    if ext not in ALLOWED_VIDEO_TYPES:
        return False
    if content_type:
        return content_type in ALLOWED_VIDEO_TYPES[ext]
    return True


def validate_image_file(filename: str, content_type: str | None, size: int) -> None:
    """Validate an image file's type and size.

    Args:
        filename: Original filename of the uploaded file.
        content_type: MIME content type of the file.
        size: File size in bytes.

    Raises:
        InvalidFileTypeError: If the file type is not JPEG, PNG, or WebP.
        FileSizeExceededError: If the file exceeds 10MB.
    """
    if not _is_valid_image_type(filename, content_type):
        allowed = [".jpeg", ".jpg", ".png", ".webp"]
        raise InvalidFileTypeError(filename, allowed)

    if size > MAX_IMAGE_SIZE:
        raise FileSizeExceededError(filename, 10)


def validate_video_file(filename: str, content_type: str | None, size: int) -> None:
    """Validate a video file's type and size.

    Args:
        filename: Original filename of the uploaded file.
        content_type: MIME content type of the file.
        size: File size in bytes.

    Raises:
        InvalidFileTypeError: If the file type is not MP4 or WebM.
        FileSizeExceededError: If the file exceeds 100MB.
    """
    if not _is_valid_video_type(filename, content_type):
        allowed = [".mp4", ".webm"]
        raise InvalidFileTypeError(filename, allowed)

    if size > MAX_VIDEO_SIZE:
        raise FileSizeExceededError(filename, 100)


def _generate_unique_filename(original_filename: str) -> str:
    """Generate a unique filename while preserving the original extension."""
    ext = _get_file_extension(original_filename)
    unique_id = uuid.uuid4().hex[:12]
    stem = Path(original_filename).stem
    # Sanitize stem: replace spaces and special chars
    safe_stem = "".join(c if c.isalnum() or c in "-_" else "_" for c in stem)
    return f"{safe_stem}_{unique_id}{ext}"


async def save_image(
    file: UploadFile, return_id: str
) -> str:
    """Save an uploaded image file to storage.

    Args:
        file: The uploaded image file.
        return_id: The return request ID for path organization.

    Returns:
        The relative file path where the image was stored (e.g., uploads/{return_id}/{filename}).

    Raises:
        InvalidFileTypeError: If the file type is not JPEG, PNG, or WebP.
        FileSizeExceededError: If the file exceeds 10MB.
    """
    content = await file.read()
    filename = file.filename or "image.jpg"
    content_type = file.content_type

    validate_image_file(filename, content_type, len(content))

    unique_filename = _generate_unique_filename(filename)
    return_dir = UPLOAD_DIR / return_id
    return_dir.mkdir(parents=True, exist_ok=True)

    file_path = return_dir / unique_filename

    async with aiofiles.open(file_path, "wb") as f:
        await f.write(content)

    # Reset file position for potential re-reads
    await file.seek(0)

    return str(file_path).replace("\\", "/")


async def save_video(
    file: UploadFile, return_id: str
) -> str:
    """Save an uploaded video file to storage.

    Args:
        file: The uploaded video file.
        return_id: The return request ID for path organization.

    Returns:
        The relative file path where the video was stored (e.g., uploads/{return_id}/{filename}).

    Raises:
        InvalidFileTypeError: If the file type is not MP4 or WebM.
        FileSizeExceededError: If the file exceeds 100MB.
    """
    content = await file.read()
    filename = file.filename or "video.mp4"
    content_type = file.content_type

    validate_video_file(filename, content_type, len(content))

    unique_filename = _generate_unique_filename(filename)
    return_dir = UPLOAD_DIR / return_id
    return_dir.mkdir(parents=True, exist_ok=True)

    file_path = return_dir / unique_filename

    async with aiofiles.open(file_path, "wb") as f:
        await f.write(content)

    # Reset file position for potential re-reads
    await file.seek(0)

    return str(file_path).replace("\\", "/")


def get_file_path(return_id: str, filename: str) -> Path:
    """Get the full path for a stored file.

    Args:
        return_id: The return request ID.
        filename: The stored filename.

    Returns:
        The full Path object for the file.
    """
    return UPLOAD_DIR / return_id / filename


def file_exists(return_id: str, filename: str) -> bool:
    """Check if a file exists in storage.

    Args:
        return_id: The return request ID.
        filename: The stored filename.

    Returns:
        True if the file exists, False otherwise.
    """
    return get_file_path(return_id, filename).exists()


def list_files(return_id: str) -> list[str]:
    """List all files stored for a given return request.

    Args:
        return_id: The return request ID.

    Returns:
        List of filenames stored for the return request.
    """
    return_dir = UPLOAD_DIR / return_id
    if not return_dir.exists():
        return []
    return [f.name for f in return_dir.iterdir() if f.is_file()]


def delete_file(return_id: str, filename: str) -> bool:
    """Delete a specific file from storage.

    Args:
        return_id: The return request ID.
        filename: The filename to delete.

    Returns:
        True if the file was deleted, False if it didn't exist.
    """
    file_path = get_file_path(return_id, filename)
    if file_path.exists():
        file_path.unlink()
        return True
    return False

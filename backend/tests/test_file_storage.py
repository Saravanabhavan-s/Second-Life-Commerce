"""Tests for the file storage utility."""

import os
import shutil
from io import BytesIO
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.services.file_storage import (
    UPLOAD_DIR,
    FileSizeExceededError,
    InvalidFileTypeError,
    delete_file,
    ensure_upload_directory,
    file_exists,
    get_file_path,
    list_files,
    save_image,
    save_video,
    validate_image_file,
    validate_video_file,
)


@pytest.fixture(autouse=True)
def cleanup_uploads():
    """Clean up the uploads directory after each test."""
    yield
    if UPLOAD_DIR.exists():
        shutil.rmtree(UPLOAD_DIR)


class TestEnsureUploadDirectory:
    def test_creates_directory_if_not_exists(self):
        if UPLOAD_DIR.exists():
            shutil.rmtree(UPLOAD_DIR)
        ensure_upload_directory()
        assert UPLOAD_DIR.exists()
        assert UPLOAD_DIR.is_dir()

    def test_no_error_if_directory_already_exists(self):
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        ensure_upload_directory()
        assert UPLOAD_DIR.exists()


class TestValidateImageFile:
    def test_valid_jpeg(self):
        validate_image_file("photo.jpg", "image/jpeg", 5 * 1024 * 1024)

    def test_valid_png(self):
        validate_image_file("photo.png", "image/png", 1 * 1024 * 1024)

    def test_valid_webp(self):
        validate_image_file("photo.webp", "image/webp", 2 * 1024 * 1024)

    def test_invalid_type_gif(self):
        with pytest.raises(InvalidFileTypeError) as exc_info:
            validate_image_file("photo.gif", "image/gif", 1024)
        assert "photo.gif" in str(exc_info.value)

    def test_invalid_type_bmp(self):
        with pytest.raises(InvalidFileTypeError):
            validate_image_file("photo.bmp", "image/bmp", 1024)

    def test_exceeds_size_limit(self):
        with pytest.raises(FileSizeExceededError) as exc_info:
            validate_image_file("photo.jpg", "image/jpeg", 11 * 1024 * 1024)
        assert "10MB" in str(exc_info.value)

    def test_exactly_at_size_limit(self):
        # Should not raise — exactly 10MB is allowed
        validate_image_file("photo.jpg", "image/jpeg", 10 * 1024 * 1024)

    def test_no_content_type_valid_extension(self):
        # When content_type is None, only extension is checked
        validate_image_file("photo.png", None, 1024)

    def test_mismatched_content_type(self):
        # Extension says .png but content_type says image/jpeg
        with pytest.raises(InvalidFileTypeError):
            validate_image_file("photo.png", "image/jpeg", 1024)


class TestValidateVideoFile:
    def test_valid_mp4(self):
        validate_video_file("clip.mp4", "video/mp4", 50 * 1024 * 1024)

    def test_valid_webm(self):
        validate_video_file("clip.webm", "video/webm", 30 * 1024 * 1024)

    def test_invalid_type_avi(self):
        with pytest.raises(InvalidFileTypeError) as exc_info:
            validate_video_file("clip.avi", "video/avi", 1024)
        assert "clip.avi" in str(exc_info.value)

    def test_exceeds_size_limit(self):
        with pytest.raises(FileSizeExceededError) as exc_info:
            validate_video_file("clip.mp4", "video/mp4", 101 * 1024 * 1024)
        assert "100MB" in str(exc_info.value)

    def test_exactly_at_size_limit(self):
        validate_video_file("clip.mp4", "video/mp4", 100 * 1024 * 1024)

    def test_no_content_type_valid_extension(self):
        validate_video_file("clip.webm", None, 1024)


class TestSaveImage:
    @pytest.mark.asyncio
    async def test_saves_valid_image(self):
        file = MagicMock()
        file.filename = "test_photo.jpg"
        file.content_type = "image/jpeg"
        file.read = AsyncMock(return_value=b"\xff\xd8\xff" + b"\x00" * 1000)
        file.seek = AsyncMock()

        result = await save_image(file, "return-123")

        assert "uploads/return-123/" in result
        assert result.endswith(".jpg")
        # File should exist on disk
        assert Path(result).exists()

    @pytest.mark.asyncio
    async def test_rejects_invalid_type(self):
        file = MagicMock()
        file.filename = "test.gif"
        file.content_type = "image/gif"
        file.read = AsyncMock(return_value=b"\x00" * 1000)
        file.seek = AsyncMock()

        with pytest.raises(InvalidFileTypeError):
            await save_image(file, "return-123")

    @pytest.mark.asyncio
    async def test_rejects_oversized_file(self):
        file = MagicMock()
        file.filename = "big.jpg"
        file.content_type = "image/jpeg"
        file.read = AsyncMock(return_value=b"\x00" * (11 * 1024 * 1024))
        file.seek = AsyncMock()

        with pytest.raises(FileSizeExceededError):
            await save_image(file, "return-123")


class TestSaveVideo:
    @pytest.mark.asyncio
    async def test_saves_valid_video(self):
        file = MagicMock()
        file.filename = "clip.mp4"
        file.content_type = "video/mp4"
        file.read = AsyncMock(return_value=b"\x00" * 5000)
        file.seek = AsyncMock()

        result = await save_video(file, "return-456")

        assert "uploads/return-456/" in result
        assert result.endswith(".mp4")
        assert Path(result).exists()

    @pytest.mark.asyncio
    async def test_rejects_invalid_video_type(self):
        file = MagicMock()
        file.filename = "clip.avi"
        file.content_type = "video/avi"
        file.read = AsyncMock(return_value=b"\x00" * 1000)
        file.seek = AsyncMock()

        with pytest.raises(InvalidFileTypeError):
            await save_video(file, "return-456")

    @pytest.mark.asyncio
    async def test_rejects_oversized_video(self):
        file = MagicMock()
        file.filename = "big.mp4"
        file.content_type = "video/mp4"
        file.read = AsyncMock(return_value=b"\x00" * (101 * 1024 * 1024))
        file.seek = AsyncMock()

        with pytest.raises(FileSizeExceededError):
            await save_video(file, "return-456")


class TestFileOperations:
    def test_get_file_path(self):
        path = get_file_path("return-123", "photo.jpg")
        expected = UPLOAD_DIR / "return-123" / "photo.jpg"
        assert path == expected

    def test_file_exists_true(self):
        return_dir = UPLOAD_DIR / "return-789"
        return_dir.mkdir(parents=True, exist_ok=True)
        (return_dir / "test.jpg").write_bytes(b"test")

        assert file_exists("return-789", "test.jpg") is True

    def test_file_exists_false(self):
        assert file_exists("return-789", "nonexistent.jpg") is False

    def test_list_files_empty(self):
        assert list_files("nonexistent-return") == []

    def test_list_files_with_files(self):
        return_dir = UPLOAD_DIR / "return-abc"
        return_dir.mkdir(parents=True, exist_ok=True)
        (return_dir / "img1.jpg").write_bytes(b"a")
        (return_dir / "img2.png").write_bytes(b"b")

        files = list_files("return-abc")
        assert sorted(files) == ["img1.jpg", "img2.png"]

    def test_delete_file_exists(self):
        return_dir = UPLOAD_DIR / "return-del"
        return_dir.mkdir(parents=True, exist_ok=True)
        (return_dir / "to_delete.jpg").write_bytes(b"data")

        result = delete_file("return-del", "to_delete.jpg")
        assert result is True
        assert not (return_dir / "to_delete.jpg").exists()

    def test_delete_file_not_exists(self):
        result = delete_file("return-del", "nonexistent.jpg")
        assert result is False

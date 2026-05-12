import os
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import settings


async def save_upload(file: UploadFile, subfolder: str = "uploads") -> tuple[str, int]:
    """Save an uploaded file and return (storage_key, file_size_bytes)."""
    ext = Path(file.filename or "file").suffix
    key = f"{subfolder}/{uuid.uuid4()}{ext}"
    dest = Path(settings.upload_dir) / key
    dest.parent.mkdir(parents=True, exist_ok=True)

    content = await file.read()
    dest.write_bytes(content)
    return key, len(content)


def get_file_path(storage_key: str) -> Path:
    return Path(settings.upload_dir) / storage_key


def delete_file(storage_key: str) -> None:
    path = get_file_path(storage_key)
    if path.exists():
        os.remove(path)

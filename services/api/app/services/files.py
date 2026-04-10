import hashlib
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
LOG_EXTENSIONS = {".txt", ".log", ".json"}


def validate_attachment(file: UploadFile, evidence_type: str) -> bytes:
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Evidence file is required.")

    extension = Path(file.filename).suffix.lower()

    if evidence_type == "image" and extension not in IMAGE_EXTENSIONS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported screenshot format.")

    if evidence_type == "log" and extension not in LOG_EXTENSIONS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported log format.")

    contents = file.file.read()
    if not contents:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Evidence file is empty.")

    if len(contents) > settings.max_upload_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Evidence file exceeds the size limit.")

    return contents


def persist_attachment(incident_id: str, file: UploadFile, contents: bytes) -> tuple[str, str]:
    extension = Path(file.filename or "").suffix.lower()
    return persist_attachment_bytes(incident_id, file.filename or f"evidence{extension}", contents)


def persist_attachment_bytes(incident_id: str, filename: str, contents: bytes) -> tuple[str, str]:
    extension = Path(filename).suffix.lower()
    stored_name = f"{uuid4().hex}{extension}"
    incident_dir = Path(settings.storage_root) / "incidents" / incident_id
    incident_dir.mkdir(parents=True, exist_ok=True)
    stored_path = incident_dir / stored_name
    stored_path.write_bytes(contents)
    return stored_name, str(stored_path)


def sha256_hex(contents: bytes) -> str:
    return hashlib.sha256(contents).hexdigest()


def read_text_preview(file_path: str, max_chars: int = 6000) -> str:
    raw = Path(file_path).read_bytes()[:max_chars]
    return raw.decode("utf-8", errors="ignore")

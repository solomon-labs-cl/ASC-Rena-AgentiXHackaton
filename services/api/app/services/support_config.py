from __future__ import annotations

import io
import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import UploadFile

from app.core.config import settings


@dataclass(slots=True)
class SupportPreset:
    preset_id: str
    name: str
    description: str
    base_system_prompt: str


@dataclass(slots=True)
class SupportProfile:
    active_preset_id: str
    tone: str
    response_length: str
    extra_instructions: str
    base_system_prompt_override: str


@dataclass(slots=True)
class SupportContextDocument:
    document_id: str
    title: str
    file_name: str
    file_type: str
    size_bytes: int
    uploaded_at: datetime
    snippet: str
    tags: list[str]
    text_path: str
    source_path: str


ALLOWED_SUPPORT_CONTEXT_EXTENSIONS = {".txt", ".md", ".json", ".pdf"}


def _resolve_repo_root() -> Path:
    current = Path(__file__).resolve()
    for candidate in [current, *current.parents]:
        if (candidate / "configs").exists() and (candidate / "services").exists():
            return candidate
    return current.parents[2]


REPO_ROOT = _resolve_repo_root()


def _configs_root() -> Path:
    primary_root = Path("/app/configs/support")
    local_root = REPO_ROOT / "configs/support"
    return primary_root if primary_root.exists() else local_root


def _storage_root() -> Path:
    configured = Path(settings.storage_root) / "support-context"
    local_root = REPO_ROOT / "storage_local/support-context"
    if str(configured).startswith("/app/"):
        return configured if configured.exists() else local_root
    return configured if configured.is_absolute() else REPO_ROOT / configured


def _presets_path() -> Path:
    return _configs_root() / "presets.json"


def _profile_path() -> Path:
    return _configs_root() / "profile.json"


def _index_path() -> Path:
    return _storage_root() / "index.json"


def _bundled_context_root() -> Path:
    return _configs_root() / "context"


def _normalize_whitespace(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _safe_snippet(value: str, limit: int = 220) -> str:
    normalized = _normalize_whitespace(value)
    return normalized[:limit].rstrip()


def _store_path_value(path: Path) -> str:
    try:
        return str(path.relative_to(_storage_root()))
    except ValueError:
        return str(path)


def _resolve_document_path(raw_path: str) -> str:
    path = Path(raw_path)
    if path.is_absolute():
        return str(path)
    return str(_storage_root() / path)


def _ensure_files() -> None:
    _configs_root().mkdir(parents=True, exist_ok=True)
    _storage_root().mkdir(parents=True, exist_ok=True)
    if not _index_path().exists():
        _index_path().write_text(json.dumps({"documents": []}, indent=2), encoding="utf-8")
    _bootstrap_bundled_context_documents()


def _bootstrap_bundled_context_documents() -> None:
    bundled_root = _bundled_context_root()
    if not bundled_root.exists():
        return

    rows = _read_context_index()
    known_files = {str(row.get("file_name", "")).lower() for row in rows}
    next_rows = list(rows)

    for file_path in sorted(bundled_root.glob("*.json")):
        if file_path.name.lower() in known_files:
            continue

        contents = file_path.read_bytes()
        extracted_text = _extract_text_from_upload(file_path.name, contents)
        document_id = f"CTX-{uuid4().hex[:8].upper()}"
        uploaded_at = datetime.now(UTC)
        source_path = _storage_root() / f"{document_id}.json"
        text_path = _storage_root() / f"{document_id}.txt"
        source_path.write_bytes(contents)
        text_path.write_text(extracted_text, encoding="utf-8")

        try:
            parsed = json.loads(contents.decode("utf-8"))
        except json.JSONDecodeError:
            parsed = {}

        title = str(parsed.get("title") or file_path.stem.replace("-", " ").replace("_", " ").title())
        tags = parsed.get("tags")
        normalized_tags = [str(tag) for tag in tags] if isinstance(tags, list) else ["JSON", "Support context"]

        next_rows.append(
            {
                "document_id": document_id,
                "title": title,
                "file_name": file_path.name,
                "file_type": "json",
                "size_bytes": len(contents),
                "uploaded_at": uploaded_at.isoformat(),
                "snippet": _safe_snippet(extracted_text),
                "tags": normalized_tags,
                "text_path": _store_path_value(text_path),
                "source_path": _store_path_value(source_path),
            }
        )

    if len(next_rows) != len(rows):
        _save_context_index(next_rows)


def load_support_presets() -> list[SupportPreset]:
    _ensure_files()
    document = json.loads(_presets_path().read_text(encoding="utf-8"))
    return [
        SupportPreset(
            preset_id=str(item["preset_id"]),
            name=str(item["name"]),
            description=str(item["description"]),
            base_system_prompt=str(item["base_system_prompt"]),
        )
        for item in document.get("presets", [])
    ]


def load_support_profile() -> SupportProfile:
    _ensure_files()
    document = json.loads(_profile_path().read_text(encoding="utf-8"))
    return SupportProfile(
        active_preset_id=str(document.get("active_preset_id", "default")),
        tone=str(document.get("tone", "Warm and professional")),
        response_length=str(document.get("response_length", "Brief")),
        extra_instructions=str(document.get("extra_instructions", "")),
        base_system_prompt_override=str(document.get("base_system_prompt_override", "")),
    )


def save_support_profile(
    *,
    active_preset_id: str,
    tone: str,
    response_length: str,
    extra_instructions: str,
    base_system_prompt_override: str,
) -> SupportProfile:
    _ensure_files()
    _profile_path().write_text(
        json.dumps(
            {
                "active_preset_id": active_preset_id,
                "tone": tone,
                "response_length": response_length,
                "extra_instructions": extra_instructions,
                "base_system_prompt_override": base_system_prompt_override,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return load_support_profile()


def _load_context_index() -> list[dict[str, Any]]:
    _ensure_files()
    return _read_context_index()


def _read_context_index() -> list[dict[str, Any]]:
    document = json.loads(_index_path().read_text(encoding="utf-8"))
    return list(document.get("documents", []))


def _save_context_index(documents: list[dict[str, Any]]) -> None:
    _configs_root().mkdir(parents=True, exist_ok=True)
    _storage_root().mkdir(parents=True, exist_ok=True)
    _index_path().write_text(json.dumps({"documents": documents}, indent=2), encoding="utf-8")


def list_support_context_documents() -> list[SupportContextDocument]:
    rows = _load_context_index()
    documents = [
        SupportContextDocument(
            document_id=str(row["document_id"]),
            title=str(row["title"]),
            file_name=str(row["file_name"]),
            file_type=str(row["file_type"]),
            size_bytes=int(row["size_bytes"]),
            uploaded_at=datetime.fromisoformat(str(row["uploaded_at"])),
            snippet=str(row.get("snippet", "")),
            tags=[str(tag) for tag in row.get("tags", [])],
            text_path=_resolve_document_path(str(row["text_path"])),
            source_path=_resolve_document_path(str(row["source_path"])),
        )
        for row in rows
    ]
    return sorted(documents, key=lambda item: item.uploaded_at, reverse=True)


def _extract_text_from_upload(file_name: str, contents: bytes) -> str:
    suffix = Path(file_name).suffix.lower()
    if suffix not in ALLOWED_SUPPORT_CONTEXT_EXTENSIONS:
        raise ValueError("Only .txt, .md, .json, and .pdf files are supported.")
    if suffix in {".txt", ".md"}:
        return contents.decode("utf-8", errors="replace")
    if suffix == ".json":
        try:
            parsed = json.loads(contents.decode("utf-8", errors="replace"))
            return json.dumps(parsed, indent=2)
        except json.JSONDecodeError:
            return contents.decode("utf-8", errors="replace")
    try:
        from pypdf import PdfReader
    except ModuleNotFoundError as exc:
        raise ValueError("PDF support requires the pypdf package in the API environment.") from exc
    reader = PdfReader(io.BytesIO(contents))
    return "\n".join(page.extract_text() or "" for page in reader.pages).strip()


def upload_support_context_document(file: UploadFile) -> SupportContextDocument:
    file_name = file.filename or "context.txt"
    suffix = Path(file_name).suffix.lower()
    if suffix not in ALLOWED_SUPPORT_CONTEXT_EXTENSIONS:
        raise ValueError("Only .txt, .md, .json, and .pdf files are supported.")

    contents = file.file.read()
    extracted_text = _extract_text_from_upload(file_name, contents)
    if not _normalize_whitespace(extracted_text):
        raise ValueError("The uploaded file did not produce usable text.")

    document_id = f"CTX-{uuid4().hex[:8].upper()}"
    uploaded_at = datetime.now(UTC)
    source_path = _storage_root() / f"{document_id}{suffix}"
    text_path = _storage_root() / f"{document_id}.txt"
    source_path.write_bytes(contents)
    text_path.write_text(extracted_text, encoding="utf-8")

    title = Path(file_name).stem.replace("-", " ").replace("_", " ").strip().title() or "Support context"
    row = {
        "document_id": document_id,
        "title": title,
        "file_name": file_name,
        "file_type": suffix.removeprefix("."),
        "size_bytes": len(contents),
        "uploaded_at": uploaded_at.isoformat(),
        "snippet": _safe_snippet(extracted_text),
        "tags": [suffix.removeprefix(".").upper(), "Support context"],
        "text_path": _store_path_value(text_path),
        "source_path": _store_path_value(source_path),
    }
    rows = _load_context_index()
    rows.append(row)
    _save_context_index(rows)
    return SupportContextDocument(
        document_id=document_id,
        title=title,
        file_name=file_name,
        file_type=suffix.removeprefix("."),
        size_bytes=len(contents),
        uploaded_at=uploaded_at,
        snippet=str(row["snippet"]),
        tags=[str(tag) for tag in row["tags"]],
        text_path=_resolve_document_path(str(row["text_path"])),
        source_path=_resolve_document_path(str(row["source_path"])),
    )


def _tokenize(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", value.lower()))


def retrieve_support_context(query: str, history_text: str, limit: int = 3) -> list[SupportContextDocument]:
    documents = list_support_context_documents()
    if not documents:
        return []

    query_tokens = _tokenize(f"{query} {history_text}")
    ranked: list[tuple[int, SupportContextDocument]] = []
    for document in documents:
        try:
            extracted_text = Path(document.text_path).read_text(encoding="utf-8")
        except FileNotFoundError:
            continue
        score = len(query_tokens & _tokenize(extracted_text))
        if score == 0 and query_tokens:
            continue
        ranked.append((score, document))

    ranked.sort(key=lambda item: (item[0], item[1].uploaded_at.timestamp()), reverse=True)
    if ranked:
        return [document for _, document in ranked[:limit]]
    return documents[:limit]


def get_resolved_support_prompt() -> tuple[SupportProfile, list[SupportPreset], str]:
    presets = load_support_presets()
    profile = load_support_profile()
    selected_preset = next((preset for preset in presets if preset.preset_id == profile.active_preset_id), presets[0])
    base_prompt = profile.base_system_prompt_override.strip() or selected_preset.base_system_prompt
    response_length_instruction = {
        "Brief": "Keep the visible reply under 18 words whenever possible.",
        "Balanced": "Keep the visible reply concise and operational, usually under 28 words.",
        "Detailed": "Keep the visible reply concise but allow a little more context when needed.",
    }.get(profile.response_length, "Keep the visible reply concise and operational.")
    resolved = (
        f"{base_prompt} "
        f"Use a {profile.tone.lower()} tone. "
        f"{response_length_instruction} "
        f"Additional instructions: {profile.extra_instructions.strip() or 'None.'}"
    ).strip()
    return profile, presets, resolved

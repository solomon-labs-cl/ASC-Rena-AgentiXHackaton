from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import yaml
from openai import OpenAI
from qdrant_client import QdrantClient
from qdrant_client.http import models
from sqlalchemy import delete
from sqlalchemy.orm import Session
from uuid import uuid4

from app.core.config import settings
from app.models.knowledge import KnowledgeChunkRecord, KnowledgeIndexRun, KnowledgeSourceRecord


@dataclass(slots=True)
class KnowledgeSource:
    source_id: str
    title: str
    source_type: str
    domain: str | None
    owner_team: str | None
    content: str
    path: str
    content_hash: str


@dataclass(slots=True)
class RetrievalHit:
    source_id: str
    title: str
    source_type: str
    domain: str | None
    owner_team: str | None
    snippet: str
    score: float
    path: str


@dataclass(slots=True)
class KnowledgeIndexState:
    collection_name: str
    backend: str
    status: str
    total_documents: int
    total_chunks: int
    last_indexed_at: datetime | None
    last_error: str | None
    sources: list[KnowledgeSource]


def _knowledge_seed_root() -> Path:
    primary_root = Path(settings.knowledge_seed_root)
    local_root = Path("knowledge/seed")
    return primary_root if primary_root.exists() else local_root


def _slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def _sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _read_markdown_heading(contents: str) -> str:
    for line in contents.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped.removeprefix("# ").strip()
    return "Untitled Knowledge Source"


def _read_markdown_metadata(contents: str, field_name: str) -> str | None:
    prefix = f"{field_name}:"
    for line in contents.splitlines():
        stripped = line.strip()
        if stripped.lower().startswith(prefix.lower()):
            return stripped.split(":", 1)[1].strip() or None
    return None


def _read_runbook_owner(contents: str) -> str | None:
    owner_heading = "## Owner"
    lines = contents.splitlines()
    for index, line in enumerate(lines):
        if line.strip() != owner_heading:
            continue
        for candidate in lines[index + 1 :]:
            stripped = candidate.strip().lstrip("-").strip()
            if stripped:
                return stripped
    return None


def load_knowledge_sources() -> list[KnowledgeSource]:
    root = _knowledge_seed_root()
    if not root.exists():
        return []

    sources: list[KnowledgeSource] = []

    for file_path in sorted(root.rglob("*.md")):
        contents = file_path.read_text(encoding="utf-8").strip()
        source_type = file_path.parent.name[:-1] if file_path.parent.name.endswith("s") else file_path.parent.name
        title = _read_markdown_heading(contents)
        domain = _read_markdown_metadata(contents, "Domain")
        owner_team = _read_markdown_metadata(contents, "Owner")
        if source_type == "runbook" and not owner_team:
            owner_team = _read_runbook_owner(contents)
        sources.append(
            KnowledgeSource(
                source_id=file_path.stem,
                title=title,
                source_type=source_type,
                domain=domain,
                owner_team=owner_team,
                content=contents,
                path=str(file_path),
                content_hash=_sha256_text(contents),
            )
        )

    ownership_path = root / "ownership" / "teams.yaml"
    if ownership_path.exists():
        document = yaml.safe_load(ownership_path.read_text(encoding="utf-8")) or {}
        for team in document.get("teams", []):
            team_name = str(team.get("name", "")).strip()
            if not team_name:
                continue
            domains = [str(domain).strip() for domain in team.get("domains", []) if str(domain).strip()]
            content = (
                f"Team {team_name} owns the following domains: {', '.join(domains)}."
                if domains
                else f"Team {team_name} is available for operational routing."
            )
            sources.append(
                KnowledgeSource(
                    source_id=f"team-{_slugify(team_name)}",
                    title=f"{team_name} ownership map",
                    source_type="ownership",
                    domain=domains[0] if domains else None,
                    owner_team=team_name,
                    content=content,
                    path=str(ownership_path),
                    content_hash=_sha256_text(content),
                )
            )

    return sources


def _chunk_text(contents: str, chunk_size: int = 550) -> list[str]:
    paragraphs = [paragraph.strip() for paragraph in re.split(r"\n\s*\n", contents) if paragraph.strip()]
    chunks: list[str] = []
    current = ""

    for paragraph in paragraphs:
        candidate = paragraph if not current else f"{current}\n\n{paragraph}"
        if len(candidate) <= chunk_size:
            current = candidate
            continue

        if current:
            chunks.append(current)

        if len(paragraph) <= chunk_size:
            current = paragraph
            continue

        words = paragraph.split()
        current = ""
        for word in words:
            next_value = word if not current else f"{current} {word}"
            if len(next_value) <= chunk_size:
                current = next_value
                continue
            if current:
                chunks.append(current)
            current = word

    if current:
        chunks.append(current)

    return chunks


def _normalize_tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _local_embedding(text: str) -> list[float]:
    size = settings.embeddings_vector_size
    vector = [0.0] * size
    tokens = _normalize_tokens(text) or ["empty"]

    for token in tokens:
        index = int(hashlib.sha256(token.encode("utf-8")).hexdigest(), 16) % size
        vector[index] += 1.0

    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def _embed_texts(texts: list[str]) -> tuple[str, list[list[float]]]:
    if settings.openai_api_key:
        client = OpenAI(api_key=settings.openai_api_key)
        response = client.embeddings.create(model=settings.openai_model_embeddings, input=texts)
        return "openai", [list(item.embedding) for item in response.data]
    return "local-fallback", [_local_embedding(text) for text in texts]


def _build_qdrant_client() -> QdrantClient:
    return QdrantClient(url=settings.qdrant_url, timeout=3.0)


def _manifest_hash(sources: list[KnowledgeSource]) -> str:
    manifest = "|".join(f"{source.source_id}:{source.content_hash}" for source in sources)
    return _sha256_text(manifest)


def _latest_run(db: Session) -> KnowledgeIndexRun | None:
    return db.query(KnowledgeIndexRun).order_by(KnowledgeIndexRun.started_at.desc()).first()


def _state_from_database(db: Session) -> KnowledgeIndexState:
    latest_run = _latest_run(db)
    source_rows = db.query(KnowledgeSourceRecord).order_by(KnowledgeSourceRecord.source_type, KnowledgeSourceRecord.title).all()
    return KnowledgeIndexState(
        collection_name=latest_run.collection_name if latest_run else settings.qdrant_collection_name,
        backend=latest_run.backend if latest_run else "unindexed",
        status=latest_run.status if latest_run else "missing",
        total_documents=len(source_rows),
        total_chunks=db.query(KnowledgeChunkRecord).count(),
        last_indexed_at=latest_run.completed_at if latest_run else None,
        last_error=latest_run.error_message if latest_run else None,
        sources=[
            KnowledgeSource(
                source_id=row.source_id,
                title=row.title,
                source_type=row.source_type,
                domain=row.domain,
                owner_team=row.owner_team,
                content=row.content,
                path=row.path,
                content_hash=row.content_hash,
            )
            for row in source_rows
        ],
    )


def sync_knowledge_index(db: Session, force: bool = False) -> KnowledgeIndexState:
    sources = load_knowledge_sources()
    manifest_hash = _manifest_hash(sources) if sources else ""
    latest_run = _latest_run(db)

    if (
        latest_run
        and latest_run.status in {"ready", "degraded"}
        and latest_run.manifest_hash == manifest_hash
        and not force
        and db.query(KnowledgeSourceRecord).count() > 0
        and db.query(KnowledgeChunkRecord).count() > 0
    ):
        return _state_from_database(db)

    started_at = datetime.now(UTC)
    run = KnowledgeIndexRun(
        id=f"KIDX-{uuid4().hex[:8].upper()}",
        collection_name=settings.qdrant_collection_name,
        embedding_model=settings.openai_model_embeddings,
        backend="starting",
        status="running",
        manifest_hash=manifest_hash,
        total_documents=len(sources),
        total_chunks=0,
        error_message=None,
        started_at=started_at,
        completed_at=None,
    )
    db.add(run)
    db.commit()

    if not sources:
        run.backend = "seed-missing"
        run.status = "failed"
        run.error_message = "Knowledge seed directory is empty."
        run.completed_at = datetime.now(UTC)
        db.add(run)
        db.commit()
        return _state_from_database(db)

    chunks: list[tuple[KnowledgeSource, int, str]] = []
    for source in sources:
        for chunk_index, chunk in enumerate(_chunk_text(source.content)):
            chunks.append((source, chunk_index, chunk))

    backend = "postgres-only"
    status = "degraded"
    error_message: str | None = None
    embedding_backend = "local-fallback"

    try:
        embedding_backend, vectors = _embed_texts([chunk for _, _, chunk in chunks])
        vector_size = len(vectors[0]) if vectors else settings.embeddings_vector_size
    except Exception as error:
        vectors = [_local_embedding(chunk) for _, _, chunk in chunks]
        vector_size = settings.embeddings_vector_size
        error_message = f"Embedding generation failed: {error}"

    db.execute(delete(KnowledgeChunkRecord))
    db.execute(delete(KnowledgeSourceRecord))
    timestamp = datetime.now(UTC)
    db.add_all(
        [
            KnowledgeSourceRecord(
                source_id=source.source_id,
                title=source.title,
                source_type=source.source_type,
                domain=source.domain,
                owner_team=source.owner_team,
                path=source.path,
                content=source.content,
                content_hash=source.content_hash,
                created_at=timestamp,
                updated_at=timestamp,
            )
            for source in sources
        ]
    )
    db.add_all(
        [
            KnowledgeChunkRecord(
                point_id=f"{source.source_id}:{chunk_index}",
                source_id=source.source_id,
                chunk_index=chunk_index,
                source_type=source.source_type,
                domain=source.domain,
                owner_team=source.owner_team,
                title=source.title,
                path=source.path,
                content=chunk,
                created_at=timestamp,
            )
            for source, chunk_index, chunk in chunks
        ]
    )
    db.commit()

    try:
        client = _build_qdrant_client()
        if force and client.collection_exists(settings.qdrant_collection_name):
            client.delete_collection(settings.qdrant_collection_name)
        if not client.collection_exists(settings.qdrant_collection_name):
            client.create_collection(
                collection_name=settings.qdrant_collection_name,
                vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE),
            )

        points = [
            models.PointStruct(
                id=f"{source.source_id}:{chunk_index}",
                vector=vector,
                payload={
                    "source_id": source.source_id,
                    "title": source.title,
                    "source_type": source.source_type,
                    "domain": source.domain,
                    "owner_team": source.owner_team,
                    "path": source.path,
                    "content": chunk,
                },
            )
            for vector, (source, chunk_index, chunk) in zip(vectors, chunks, strict=True)
        ]
        client.upsert(collection_name=settings.qdrant_collection_name, points=points, wait=True)
        backend = f"qdrant/{embedding_backend}"
        status = "ready"
    except Exception as error:
        backend = "postgres-only"
        status = "degraded"
        error_message = str(error) if error_message is None else f"{error_message}; {error}"

    run.backend = backend
    run.status = status
    run.total_chunks = len(chunks)
    run.error_message = error_message
    run.completed_at = datetime.now(UTC)
    db.add(run)
    db.commit()

    return _state_from_database(db)


def get_knowledge_overview(db: Session, force_refresh: bool = False) -> KnowledgeIndexState:
    if force_refresh or _latest_run(db) is None:
        return sync_knowledge_index(db, force=force_refresh)
    return _state_from_database(db)


def _lexical_score(query: str, candidate: str, domain: str | None, candidate_domain: str | None, source_type: str) -> float:
    query_tokens = set(_normalize_tokens(query))
    candidate_tokens = set(_normalize_tokens(candidate))
    overlap = len(query_tokens & candidate_tokens)
    domain_bonus = 3 if domain and candidate_domain == domain else 0
    source_bonus = 2 if source_type == "runbook" else 1 if source_type == "incident" else 0.5
    return overlap + domain_bonus + source_bonus


def _retrieve_from_postgres(db: Session, query: str, domain: str | None, limit: int) -> list[RetrievalHit]:
    rows = db.query(KnowledgeChunkRecord).all()
    hits: list[RetrievalHit] = []
    for row in rows:
        score = _lexical_score(query, row.content, domain, row.domain, row.source_type)
        if score <= 0:
            continue
        hits.append(
            RetrievalHit(
                source_id=row.source_id,
                title=row.title,
                source_type=row.source_type,
                domain=row.domain,
                owner_team=row.owner_team,
                snippet=row.content[:220],
                score=score,
                path=row.path,
            )
        )
    hits.sort(key=lambda item: item.score, reverse=True)
    return hits[:limit]


def retrieve_context(db: Session, query: str, domain: str | None, limit: int = 5) -> tuple[str, list[RetrievalHit]]:
    state = get_knowledge_overview(db)

    if state.backend.startswith("qdrant"):
        try:
            client = _build_qdrant_client()
            _, vectors = _embed_texts([query])
            query_filter = None
            if domain:
                query_filter = models.Filter(
                    should=[models.FieldCondition(key="domain", match=models.MatchValue(value=domain))]
                )
            results = client.search(
                collection_name=settings.qdrant_collection_name,
                query_vector=vectors[0],
                limit=limit,
                with_payload=True,
                query_filter=query_filter,
            )
            hits = [
                RetrievalHit(
                    source_id=str((result.payload or {}).get("source_id", "")),
                    title=str((result.payload or {}).get("title", "Knowledge source")),
                    source_type=str((result.payload or {}).get("source_type", "context")),
                    domain=(result.payload or {}).get("domain"),
                    owner_team=(result.payload or {}).get("owner_team"),
                    snippet=str((result.payload or {}).get("content", ""))[:220],
                    score=float(getattr(result, "score", 0.0)),
                    path=str((result.payload or {}).get("path", "")),
                )
                for result in results
            ]
            if hits:
                return state.backend, hits
        except Exception:
            pass

    return "postgres-only", _retrieve_from_postgres(db, query, domain, limit)

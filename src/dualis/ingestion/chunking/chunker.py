"""Structure-aware chunking profiles (§11.4)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from dualis.contracts.common import ChunkType, DocumentStatus
from dualis.contracts.documents import Chunk, DocumentMetadata, Section
from dualis.ingestion import ids

SENTENCE_RE = re.compile(r"[^.!?]+[.!?]+|\S[^.!?]*$")

MAX_PARENT_TEXT = 2000


@dataclass(frozen=True)
class ChunkProfile:
    name: str
    target_min: int
    target_max: int
    overlap_min: int
    overlap_max: int


PROFILES: dict[str, ChunkProfile] = {
    "equipment_profile": ChunkProfile("equipment_profile", 300, 550, 60, 80),
    "operations_profile": ChunkProfile("operations_profile", 300, 600, 60, 80),
}

DEFAULT_PROFILE = "equipment_profile"


def count_tokens(text: str) -> int:
    return len(re.findall(r"\S+", text))


def _is_table(text: str) -> bool:
    lines = [line for line in text.splitlines() if line.strip()]
    has_pipe = any(line.strip().startswith("|") for line in lines)
    has_sep = any(re.match(r"^\s*\|?[\s:|-]+\|?\s*$", line) and "-" in line for line in lines)
    return has_pipe and has_sep


def _split_sentences(text: str) -> list[str]:
    return [s.strip() for s in SENTENCE_RE.findall(text) if s.strip()]


def _pack(sentences: list[str], profile: ChunkProfile) -> list[str]:
    chunks: list[str] = []
    current: list[str] = []
    current_tokens = 0
    for sentence in sentences:
        tokens = count_tokens(sentence)
        if current and current_tokens + tokens > profile.target_max:
            chunks.append(" ".join(current))
            overlap: list[str] = []
            overlap_tokens = 0
            for prev in reversed(current):
                t = count_tokens(prev)
                if overlap_tokens + t > profile.overlap_max:
                    break
                overlap.insert(0, prev)
                overlap_tokens += t
            current = overlap
            current_tokens = overlap_tokens
        current.append(sentence)
        current_tokens += tokens
    if current:
        chunks.append(" ".join(current))
    return chunks


def _chunk_type(text: str, default: ChunkType) -> ChunkType:
    if _is_table(text):
        return ChunkType.table
    return default


def chunk_document(
    metadata: DocumentMetadata,
    sections: list[Section],
    tenant_id: str,
    run_id: str,
    profile_name: str = DEFAULT_PROFILE,
    extractor_version: str = "1.0.0",
    default_chunk_type: ChunkType = ChunkType.text,
) -> list[Chunk]:
    profile = PROFILES.get(profile_name, PROFILES[DEFAULT_PROFILE])
    chunks: list[Chunk] = []
    for section in sections:
        text = section.text.strip()
        if not text:
            continue
        pieces = [text] if _is_table(text) else (_pack(_split_sentences(text), profile) or [text])
        for index, piece in enumerate(pieces):
            chash = ids.content_hash(piece)
            cid = ids.chunk_id(section.section_id, index, chash)
            chunks.append(
                Chunk(
                    chunk_id=cid,
                    tenant_id=tenant_id,
                    handbook_id=metadata.handbook_id,
                    doc_id=metadata.doc_id,
                    doc_title=metadata.title,
                    doc_type=metadata.doc_type,
                    doc_version=metadata.version,
                    section_id=section.section_id,
                    section_path=section.path,
                    parent_id=section.section_id,
                    chunk_index=index,
                    chunk_type=_chunk_type(piece, default_chunk_type),
                    text=piece,
                    parent_text=section.text[:MAX_PARENT_TEXT],
                    page_from=section.page_from,
                    page_to=section.page_to,
                    language=metadata.language,
                    authority=metadata.authority,
                    effective_from=metadata.effective_from,
                    effective_to=metadata.effective_to,
                    status=DocumentStatus.active,
                    acl_groups=metadata.acl_groups,
                    source_uri=f"{metadata.source_uri}#{section.section_id}",
                    content_hash=chash,
                    ingestion_run_id=run_id,
                    extractor_version=extractor_version,
                    token_count=count_tokens(piece),
                    entities=[],
                    facts=[],
                    quality_flags=[],
                )
            )
    return chunks

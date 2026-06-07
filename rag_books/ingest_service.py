from __future__ import annotations

import csv
import hashlib
import uuid
from pathlib import Path
from typing import List, Optional

from .config import AppConfig
from .domain_models import BookRecord
from .drive_client import GoogleDriveClient
from .scanner import iter_files_recursive


def compute_file_hash(path: Path, chunk_size: int = 8192) -> str:
    """
    Compute a SHA256 hash for the given file.

    This function is used for deduplication: if two files produce the
    same hash, we treat them as identical and only upload one copy.
    """
    sha = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(chunk_size):
            sha.update(chunk)
    return sha.hexdigest()


def infer_title_from_filename(path: Path) -> str:
    """
    Infer a human-readable title from a file name.

    Example:
        'learning_openstack-cloud.pdf' -> 'Learning Openstack Cloud'

    This is a heuristic and can be replaced or enhanced later
    to use metadata (e.g. PDF properties) or an LLM-based extractor.
    """
    stem = path.stem
    title = stem.replace("_", " ").replace("-", " ").strip()
    if not title:
        return stem
    return title.title()


def infer_domain_from_path(path: Path) -> str:
    """
    Infer a coarse domain based on the parent directories or file name.

    This is intentionally simple and should be adapted to your
    real classification rules (cloud, devops, ai, etc.).
    """
    text = str(path).lower()

    if "kubernetes" in text:
        return "Kubernetes"
    if "devops" in text:
        return "DevOps"
    if "openstack" in text:
        return "OpenStack"
    if "ceph" in text:
        return "Storage"
    if "python" in text:
        return "Python"

    # Fallback domain when no better guess is available
    return "Unknown"


def build_drive_path(
    local_root: Path,
    file_path: Path,
    drive_root_name: str,
) -> list[str]:
    """
    Build a list of path parts representing the logical path in Google Drive.

    Example:
        local_root = /data/books
        file_path  = /data/books/DevOps/OpenStack/book.pdf

        -> ["Books", "DevOps", "OpenStack"]

    The first element is always the logical Drive root name, so that
    the entire library is grouped under a single top-level folder.
    """
    relative = file_path.parent.relative_to(local_root)
    parts = [drive_root_name] + [p for p in relative.parts]
    return parts


def create_book_record(
    file_path: Path,
    drive_path_parts: list[str],
    drive_file_id: str,
    public_url: str,
) -> BookRecord:
    """
    Create a BookRecord instance with basic heuristics.

    Fields such as language, year, tags and notes are intentionally left
    blank for now and can be enriched later via either manual curation
    or automated processing.
    """
    book_id = str(uuid.uuid4())
    title = infer_title_from_filename(file_path)
    domain = infer_domain_from_path(file_path)

    drive_path_str = "Drive:/" + "/".join(drive_path_parts)

    # Future enrichment: detect language, year, tags automatically
    language = ""      # unknown at this stage
    year: Optional[int] = None
    tags = ""          # use ';' separated list later
    status = "uploaded"
    notes = ""

    return BookRecord(
        id=book_id,
        title=title,
        drive_path=drive_path_str,
        drive_file_id=drive_file_id,
        public_url=public_url,
        domain=domain,
        tags=tags,
        language=language,
        year=year,
        status=status,
        notes=notes,
    )


def write_records_to_csv(records: List[BookRecord], output_path: Path) -> None:
    """
    Persist all BookRecord entries into a CSV file.

    Columns:
        id,title,drive_path,drive_file_id,public_url,domain,
        tags,language,year,status,notes

    This index file is the bridge between your library and future RAG
    pipelines (embeddings + vector database).
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "id",
        "title",
        "drive_path",
        "drive_file_id",
        "public_url",
        "domain",
        "tags",
        "language",
        "year",
        "status",
        "notes",
    ]

    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in records:
            writer.writerow(
                {
                    "id": r.id,
                    "title": r.title,
                    "drive_path": r.drive_path,
                    "drive_file_id": r.drive_file_id,
                    "public_url": r.public_url,
                    "domain": r.domain,
                    "tags": r.tags,
                    "language": r.language,
                    "year": r.year if r.year is not None else "",
                    "status": r.status,
                    "notes": r.notes,
                }
            )


def upload_and_index(
    config: AppConfig,
    drive_client: GoogleDriveClient,
    output_csv_path: Path,
) -> List[BookRecord]:
    """
    Main ingestion routine.

    Responsibilities:
    - Scan local directory for allowed files.
    - Deduplicate files (by hash + title heuristic).
    - Mirror folder structure into Google Drive.
    - Upload files and make them public.
    - Create BookRecord entries.
    - Write all records to a CSV index.

    Returns:
        List[BookRecord]: all successfully uploaded and indexed records.
    """
    records: List[BookRecord] = []

    # Deduplication maps:
    # - seen_hashes: exact duplicates (same binary content)
    # - seen_titles: soft duplicates (same normalized title)
    seen_hashes: dict[str, Path] = {}
    seen_titles: dict[str, Path] = {}

    for file_path in iter_files_recursive(config.local_root_dir, config.allowed_extensions):
        # --- Deduplication by file hash (exact content match) ---
        file_hash = compute_file_hash(file_path)
        if file_hash in seen_hashes:
            print(f"[SKIP] Duplicate detected by hash: {file_path} == {seen_hashes[file_hash]}")
            continue

        # --- Optional heuristic deduplication by normalized title ---
        normalized_title = infer_title_from_filename(file_path).lower()
        if normalized_title in seen_titles:
            print(f"[SKIP] Possible duplicate (title-based): {file_path} == {seen_titles[normalized_title]}")
            continue

        # Mark this file as seen
        seen_hashes[file_hash] = file_path
        seen_titles[normalized_title] = file_path

        # --- Build Drive path and upload ---
        drive_path_parts = build_drive_path(
            local_root=config.local_root_dir,
            file_path=file_path,
            drive_root_name=config.google_drive_root_folder_name,
        )

        folder_id = drive_client.ensure_folder_path(drive_path_parts)
        file_id = drive_client.upload_file(file_path, folder_id)
        public_url = drive_client.make_file_public(file_id)

        # --- Create record and add to in-memory collection ---
        record = create_book_record(
            file_path=file_path,
            drive_path_parts=drive_path_parts,
            drive_file_id=file_id,
            public_url=public_url,
        )
        records.append(record)

    # Persist CSV index for later RAG usage
    write_records_to_csv(records, output_csv_path)

    print(f"[INFO] Indexed {len(records)} unique books into {output_csv_path}")
    return records

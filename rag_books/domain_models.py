from dataclasses import dataclass
from typing import Optional


@dataclass
class BookRecord:
    """
    Represents a single book/document uploaded to Google Drive.

    This record is used both as an in-memory model and as the basis
    for CSV/JSON exports and future RAG indexing.
    """
    id: str
    title: str
    drive_path: str
    drive_file_id: str
    public_url: str
    domain: str
    tags: str
    language: str
    year: Optional[int]
    status: str
    notes: str

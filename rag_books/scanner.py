from __future__ import annotations

from pathlib import Path
from typing import Iterable


def iter_files_recursive(
    root_dir: Path,
    allowed_extensions: tuple[str, ...],
) -> Iterable[Path]:
    """
    Recursively yield files under root_dir that match allowed extensions.

    Example:
        allowed_extensions = (".pdf", ".epub")
    """
    root_dir = root_dir.resolve()
    for path in root_dir.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix.lower() in allowed_extensions:
            yield path

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


@dataclass
class AppConfig:
    """
    Application configuration loaded from environment variables.

    GOOGLE_DRIVE_ROOT_FOLDER_NAME:
        Logical root folder name inside Google Drive where all books
        will be organized (e.g. "Books").

    LOCAL_ROOT_DIR:
        Local root directory to scan for documents.

    ALLOWED_EXTENSIONS:
        Comma-separated list of file extensions to consider as books.
        Example: ".pdf,.epub,.mobi"
    """
    google_drive_root_folder_name: str
    local_root_dir: Path
    allowed_extensions: tuple[str, ...]


def load_config() -> AppConfig:
    """Load configuration from environment variables and defaults."""
    drive_root = os.getenv("GOOGLE_DRIVE_ROOT_FOLDER_NAME", "Books")
    local_root = os.getenv("LOCAL_ROOT_DIR", ".")
    exts = os.getenv("ALLOWED_EXTENSIONS", ".pdf,.epub,.mobi,.azw3")

    allowed = tuple(e.strip().lower() for e in exts.split(",") if e.strip())

    return AppConfig(
        google_drive_root_folder_name=drive_root,
        local_root_dir=Path(local_root).expanduser().resolve(),
        allowed_extensions=allowed,
    )

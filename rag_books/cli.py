import argparse
from pathlib import Path

from .config import load_config
from .drive_client import GoogleDriveClient
from .ingest_service import upload_and_index


def main():
    """
    Command-line entrypoint for the ingestion application.

    Example usage:
        export LOCAL_ROOT_DIR="/data/books"
        export GOOGLE_DRIVE_ROOT_FOLDER_NAME="Books"
        python -m rag_books.cli --credentials ./credentials.json --token ./token.json --output ./data/books_index.csv
    """
    parser = argparse.ArgumentParser(
        description="Upload local books to Google Drive and generate an index CSV."
    )
    parser.add_argument(
        "--credentials",
        type=str,
        required=True,
        help="Path to Google API OAuth credentials JSON.",
    )
    parser.add_argument(
        "--token",
        type=str,
        required=True,
        help="Path to store or read the OAuth token JSON.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="./data/books_index.csv",
        help="Output CSV file path.",
    )

    args = parser.parse_args()

    config = load_config()

    credentials_path = Path(args.credentials).expanduser().resolve()
    token_path = Path(args.token).expanduser().resolve()
    output_csv = Path(args.output).expanduser().resolve()

    drive_client = GoogleDriveClient(
        credentials_path=credentials_path,
        token_path=token_path,
    )

    records = upload_and_index(config, drive_client, output_csv)
    print(f"Indexed {len(records)} books into {output_csv}")


if __name__ == "__main__":
    main()

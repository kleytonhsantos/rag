# RAG Books Ingestion App

This project is a Python application that:

1. Recursively scans a local directory for book files (PDF, EPUB, etc.).
2. Mirrors the folder structure into Google Drive.
3. Uploads each file to Google Drive and makes it publicly accessible.
4. Generates a structured CSV index containing metadata ready for RAG pipelines.

## Features

- Recursive directory scanning
- Google Drive upload with folder mirroring
- Public sharing for each file (`webViewLink`)
- CSV index with the following columns:

  - `id` – UUID for the book
  - `title` – inferred from file name
  - `drive_path` – logical path like `Drive:/Books/DevOps/OpenStack/`
  - `drive_file_id` – Google Drive file ID
  - `public_url` – Google Drive public link
  - `domain` – coarse domain (Kubernetes, DevOps, OpenStack, etc.)
  - `tags` – free-form `;`-separated tags
  - `language` – language code (optional/manual)
  - `year` – publication year (optional)
  - `status` – pipeline status (e.g. `uploaded`)
  - `notes` – free-form notes

## Requirements

- Python 3.10+
- Google Cloud project with Drive API enabled
- `credentials.json` OAuth client credentials

Install dependencies:

```bash
pip install -r requirements.txt

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional, Dict, Any

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

# Google Drive scope for file access
SCOPES = ["https://www.googleapis.com/auth/drive"]


class GoogleDriveClient:
    """
    Wrapper around Google Drive API v3 for basic operations:
    - authenticate
    - find or create folders
    - upload files
    - make files public
    """

    def __init__(self, credentials_path: Path, token_path: Path):
        self.credentials_path = credentials_path
        self.token_path = token_path
        self.service = self._authenticate()

    def _authenticate(self):
        """
        Authenticate with Google Drive API using OAuth2.

        This method expects a "credentials.json" file generated from
        Google Cloud Console and will store a token file for reuse.
        """
        creds: Optional[Credentials] = None

        if self.token_path.exists():
            creds = Credentials.from_authorized_user_file(str(self.token_path), SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(self.credentials_path), SCOPES
                )
                creds = flow.run_local_server(port=0)

            self.token_path.write_text(creds.to_json(), encoding="utf-8")

        return build("drive", "v3", credentials=creds)

    def find_or_create_folder(self, folder_name: str, parent_id: Optional[str] = None) -> str:
        """
        Find a folder by name under a given parent. If not found, create it.

        Returns the folder ID.
        """
        query_parts = [
            "mimeType='application/vnd.google-apps.folder'",
            f"name='{folder_name}'",
            "trashed=false",
        ]
        if parent_id:
            query_parts.append(f"'{parent_id}' in parents")

        query = " and ".join(query_parts)

        results = (
            self.service.files()
            .list(q=query, spaces="drive", fields="files(id, name)", pageSize=10)
            .execute()
        )
        files = results.get("files", [])
        if files:
            return files[0]["id"]

        file_metadata: Dict[str, Any] = {
            "name": folder_name,
            "mimeType": "application/vnd.google-apps.folder",
        }
        if parent_id:
            file_metadata["parents"] = [parent_id]

        folder = self.service.files().create(body=file_metadata, fields="id").execute()
        return folder["id"]

    def ensure_folder_path(self, path_parts: list[str]) -> str:
        """
        Ensure a nested folder path exists in Google Drive.

        Example:
            path_parts = ["Books", "DevOps", "OpenStack"]
        """
        parent_id: Optional[str] = None
        for part in path_parts:
            parent_id = self.find_or_create_folder(part, parent_id=parent_id)
        if parent_id is None:
            raise RuntimeError("Failed to create or resolve folder path in Drive.")
        return parent_id

    def upload_file(
        self,
        local_path: Path,
        drive_folder_id: str,
    ) -> str:
        """
        Upload a file to a specific Google Drive folder.

        Returns the file ID.
        """
        file_metadata = {
            "name": local_path.name,
            "parents": [drive_folder_id],
        }
        media = MediaFileUpload(str(local_path), resumable=True)
        uploaded = (
            self.service.files()
            .create(body=file_metadata, media_body=media, fields="id")
            .execute()
        )
        return uploaded["id"]

    def make_file_public(self, file_id: str) -> str:
        """
        Set file permission to 'anyone with the link' and return the webViewLink.
        """
        # Create public permission
        self.service.permissions().create(
            fileId=file_id,
            body={"role": "reader", "type": "anyone"},
        ).execute()

        file_info = (
            self.service.files()
            .get(fileId=file_id, fields="id, webViewLink")
            .execute()
        )
        return file_info.get("webViewLink", "")

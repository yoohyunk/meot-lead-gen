import base64
from email.mime.text import MIMEText
from googleapiclient.discovery import build
from src.google_auth import get_credentials


class GmailClient:
    def __init__(self):
        creds = get_credentials()
        self.service = build("gmail", "v1", credentials=creds)

    def create_draft(self, to: str, subject: str, body: str) -> str:
        """
        Create an email draft.
        Returns the draft ID.
        """
        message = MIMEText(body)
        message["to"] = to
        message["subject"] = subject

        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()

        draft = self.service.users().drafts().create(
            userId="me",
            body={"message": {"raw": raw}}
        ).execute()

        return draft["id"]

    def list_drafts(self, max_results: int = 10) -> list:
        """List existing drafts."""
        results = self.service.users().drafts().list(
            userId="me",
            maxResults=max_results
        ).execute()

        return results.get("drafts", [])

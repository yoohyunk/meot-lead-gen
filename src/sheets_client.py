import os
from googleapiclient.discovery import build
from src.google_auth import get_credentials

SPREADSHEET_ID = os.getenv("GOOGLE_SHEET_ID")


class SheetsClient:
    def __init__(self, spreadsheet_id: str = None):
        self.spreadsheet_id = spreadsheet_id or SPREADSHEET_ID
        if not self.spreadsheet_id:
            raise ValueError("GOOGLE_SHEET_ID is required")

        creds = get_credentials()
        self.service = build("sheets", "v4", credentials=creds)

    def append_row(self, values: list, sheet_name: str = "Leads"):
        """Append a row to the sheet."""
        range_name = f"{sheet_name}!A:Z"

        self.service.spreadsheets().values().append(
            spreadsheetId=self.spreadsheet_id,
            range=range_name,
            valueInputOption="USER_ENTERED",
            insertDataOption="INSERT_ROWS",
            body={"values": [values]}
        ).execute()

    def update_row(self, row_number: int, values: list, sheet_name: str = "Leads"):
        """Update a specific row."""
        range_name = f"{sheet_name}!A{row_number}:Z{row_number}"

        self.service.spreadsheets().values().update(
            spreadsheetId=self.spreadsheet_id,
            range=range_name,
            valueInputOption="USER_ENTERED",
            body={"values": [values]}
        ).execute()

    def get_all_rows(self, sheet_name: str = "Leads") -> list:
        """Get all rows from sheet."""
        range_name = f"{sheet_name}!A:Z"

        result = self.service.spreadsheets().values().get(
            spreadsheetId=self.spreadsheet_id,
            range=range_name
        ).execute()

        return result.get("values", [])

    def find_row_by_yelp_id(self, yelp_id: str, sheet_name: str = "Leads"):
        """Find row number by Yelp ID (assumes Yelp ID is in column B)."""
        rows = self.get_all_rows(sheet_name)

        for i, row in enumerate(rows):
            if len(row) > 1 and row[1] == yelp_id:
                return i + 1  # 1-indexed

        return None

    def setup_headers(self, sheet_name: str = "Leads"):
        """Set up header row if sheet is empty."""
        rows = self.get_all_rows(sheet_name)

        if not rows:
            headers = [
                "Name", "Yelp ID", "Website", "Score", "Status",
                "Contact Method", "Email", "Instagram", "Facebook",
                "Services Recommended", "Email Sent Date", "Response", "Notes"
            ]
            self.append_row(headers, sheet_name)

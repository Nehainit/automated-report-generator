"""Google Sheets connector."""

from typing import Any
import pandas as pd

from .base import BaseConnector
from app.models import DataSourceConfig


class GoogleSheetsConnector(BaseConnector):
    """Connector for Google Sheets."""

    def __init__(self, config: DataSourceConfig):
        super().__init__(config)
        self._client = None
        self._sheet = None

    def connect(self) -> None:
        """Connect to Google Sheets API."""
        try:
            import gspread
            from oauth2client.service_account import ServiceAccountCredentials
        except ImportError:
            raise ImportError("gspread and oauth2client are required for Google Sheets")

        from app.config import get_settings
        settings = get_settings()

        if not settings.google_sheets_credentials_path:
            raise ValueError("Google Sheets credentials path not configured")

        scope = [
            "https://spreadsheets.google.com/feeds",
            "https://www.googleapis.com/auth/drive"
        ]

        credentials = ServiceAccountCredentials.from_json_keyfile_name(
            settings.google_sheets_credentials_path,
            scope
        )
        self._client = gspread.authorize(credentials)

        if self.config.spreadsheet_id:
            spreadsheet = self._client.open_by_key(self.config.spreadsheet_id)
            sheet_name = self.config.sheet_name or spreadsheet.sheet1.title
            self._sheet = spreadsheet.worksheet(sheet_name)

    def disconnect(self) -> None:
        """Disconnect from Google Sheets."""
        self._client = None
        self._sheet = None

    def execute_query(self, query: str) -> pd.DataFrame:
        """
        Get data from the sheet.

        Query can be:
        - "*" for all data
        - "A1:D10" for a specific range
        - Column names for specific columns
        """
        if not self._sheet:
            self.connect()

        if query.strip() == "*":
            data = self._sheet.get_all_records()
            return pd.DataFrame(data)

        # Check if it's a range (like A1:D10)
        if ":" in query and query[0].isalpha():
            data = self._sheet.get(query)
            if data and len(data) > 1:
                return pd.DataFrame(data[1:], columns=data[0])
            return pd.DataFrame(data)

        # Otherwise get all data and filter columns
        data = self._sheet.get_all_records()
        df = pd.DataFrame(data)
        columns = [col.strip() for col in query.split(",")]
        return df[columns]

    def get_schema(self) -> dict[str, Any]:
        """Get sheet schema."""
        if not self._sheet:
            self.connect()

        headers = self._sheet.row_values(1)
        row_count = self._sheet.row_count

        return {
            "sheet_name": self._sheet.title,
            "columns": headers,
            "row_count": row_count,
        }

    def get_all_sheets(self) -> list[str]:
        """Get all sheet names in the spreadsheet."""
        if not self._client or not self.config.spreadsheet_id:
            self.connect()

        spreadsheet = self._client.open_by_key(self.config.spreadsheet_id)
        return [sheet.title for sheet in spreadsheet.worksheets()]

"""Google Sheets client – reads the grocery list using a service account."""

from __future__ import annotations

import gspread
from google.oauth2.service_account import Credentials

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets.readonly",
    "https://www.googleapis.com/auth/drive.readonly",
]


class SheetsClient:
    """Thin wrapper around *gspread* that returns the grocery list as a list of strings."""

    def __init__(self, config) -> None:
        self._config = config

    def get_grocery_list(self) -> list[str]:
        """Return a de-duplicated, non-empty list of grocery items from the sheet.

        The configured sheet range is read and the value of the **first column**
        in each row is used as the ingredient name.  Blank rows and the header
        row (if any) are skipped automatically.
        """
        creds = Credentials.from_service_account_file(
            self._config.credentials_file, scopes=SCOPES
        )
        client = gspread.authorize(creds)
        sheet = client.open_by_key(self._config.sheet_id)
        values = sheet.values_get(self._config.sheet_range).get("values", [])

        items: list[str] = []
        seen: set[str] = set()
        for row in values:
            if not row:
                continue
            name = str(row[0]).strip()
            if not name:
                continue
            # Skip a header row that doesn't look like an ingredient
            lower = name.lower()
            if lower in {"item", "ingredient", "grocery", "groceries", "name"}:
                continue
            key = lower
            if key not in seen:
                seen.add(key)
                items.append(name)

        return items

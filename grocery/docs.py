"""Google Docs client – reads the grocery list from a Google Doc.

The document is expected to contain one ingredient per line (plain text or a
bulleted/numbered list).  Blank lines, lines that look like section headings,
and common header words are ignored automatically.

Authentication uses a Google service-account credentials JSON file.
"""

from __future__ import annotations

from googleapiclient.discovery import build  # type: ignore
from google.oauth2.service_account import Credentials

SCOPES = [
    "https://www.googleapis.com/auth/documents.readonly",
    "https://www.googleapis.com/auth/drive.readonly",
]


class DocsClient:
    """Thin wrapper around the Google Docs API that returns the grocery list."""

    def __init__(self, config) -> None:
        self._config = config
        creds = Credentials.from_service_account_file(
            config.credentials_file, scopes=SCOPES
        )
        self._service = build("docs", "v1", credentials=creds, cache_discovery=False)

    def get_grocery_list(self) -> list[str]:
        """Return a de-duplicated, non-empty list of grocery items from the doc.

        Every paragraph in the document body is treated as a potential
        ingredient name.  Empty paragraphs, common header words, and duplicate
        entries (case-insensitive) are skipped.
        """
        doc = (
            self._service.documents()
            .get(documentId=self._config.doc_id)
            .execute()
        )

        items: list[str] = []
        seen: set[str] = set()

        body_content = doc.get("body", {}).get("content", [])
        for element in body_content:
            paragraph = element.get("paragraph")
            if not paragraph:
                continue
            # Concatenate all text runs in the paragraph
            text = "".join(
                run.get("textRun", {}).get("content", "")
                for run in paragraph.get("elements", [])
            ).strip()

            if not text:
                continue

            # Skip lines that look like section headings or common headers
            lower = text.lower()
            if lower in {
                "item",
                "ingredient",
                "ingredients",
                "grocery",
                "groceries",
                "grocery list",
                "name",
                "shopping list",
            }:
                continue

            key = lower
            if key not in seen:
                seen.add(key)
                items.append(text)

        return items

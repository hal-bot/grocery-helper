"""Persistent ingredient → product-URL cache.

The cache is stored as a plain JSON file (listed in .gitignore by default).
Each entry maps a *normalised* ingredient name to a dict containing:
  - ``url``      – the product URL on the store website
  - ``added_on`` – ISO-8601 timestamp of when the entry was first cached
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

log = logging.getLogger(__name__)


class IngredientLog:
    """Load, query, update and save the ingredient cache."""

    def __init__(self, filepath: str) -> None:
        self._path = Path(filepath)
        self._data: dict[str, dict] = {}
        self._load()

    # ── persistence ──────────────────────────────────────────────────────────

    def _load(self) -> None:
        if self._path.exists():
            try:
                with self._path.open(encoding="utf-8") as fh:
                    self._data = json.load(fh)
                log.debug("Loaded %d cached ingredients from %s", len(self._data), self._path)
            except (json.JSONDecodeError, OSError) as exc:
                log.warning("Could not read ingredient log (%s); starting fresh.", exc)
                self._data = {}

    def save(self) -> None:
        """Persist the current cache to disk."""
        with self._path.open("w", encoding="utf-8") as fh:
            json.dump(self._data, fh, indent=2, ensure_ascii=False)
        log.debug("Saved ingredient log (%d entries) to %s", len(self._data), self._path)

    # ── queries ───────────────────────────────────────────────────────────────

    @staticmethod
    def _key(name: str) -> str:
        return name.strip().lower()

    def get_cached_url(self, ingredient: str) -> Optional[str]:
        """Return the cached product URL for *ingredient*, or ``None``."""
        entry = self._data.get(self._key(ingredient))
        return entry["url"] if entry else None

    def cache_item(self, ingredient: str, url: str) -> None:
        """Store or update the product URL for *ingredient*."""
        key = self._key(ingredient)
        if key in self._data:
            self._data[key]["url"] = url
        else:
            self._data[key] = {
                "url": url,
                "added_on": datetime.now(timezone.utc).isoformat(),
            }
        log.debug("Cached '%s' → %s", ingredient, url)

    def all_items(self) -> list[dict]:
        """Return all cached items as a sorted list of dicts."""
        return sorted(
            [{"ingredient": k, **v} for k, v in self._data.items()],
            key=lambda x: x["ingredient"],
        )

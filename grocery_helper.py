#!/usr/bin/env python3
"""grocery_helper.py – main entry point.

Usage::

    python grocery_helper.py

The script:
  1. Reads your grocery list from Google Sheets.
  2. Opens a browser and logs into your configured grocery store.
  3. For each ingredient:
     - Checks the local ingredient cache for a previously found product URL.
     - If cached: navigates directly to that URL and adds to cart.
     - If not cached: searches the store and adds the first matching result.
  4. Collects ingredients that could not be added automatically.
  5. For each unfound ingredient, prompts you to paste a product URL or skip it.
  6. Saves the updated ingredient cache.
  7. Alerts you that the cart is ready (console + optional desktop/email).

NOTE: The script **never** checks out.  Review the cart yourself and proceed
      when you're ready.
"""

from __future__ import annotations

import asyncio
import logging
import sys

from grocery.config import Config
from grocery.ingredient_log import IngredientLog
from grocery.notifier import notify
from grocery.sheets import SheetsClient
from grocery.store import StoreClient

# ── logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


async def _process_ingredient(
    item: str,
    store: StoreClient,
    ingredient_log: IngredientLog,
    added: list[str],
    not_found: list[str],
) -> None:
    """Try to add *item* to the cart using the cache or a fresh search."""
    cached_url = ingredient_log.get_cached_url(item)

    if cached_url:
        log.info("[cache] '%s' → %s", item, cached_url)
        success = await store.add_to_cart_by_url(cached_url, item)
        if success:
            added.append(item)
            return
        # Cached URL may be stale – fall through to search
        log.warning("Cached URL for '%s' failed; falling back to search.", item)

    success, url = await store.search_and_add(item)
    if success and url:
        ingredient_log.cache_item(item, url)
        added.append(item)
    else:
        not_found.append(item)


async def _handle_not_found(
    not_found: list[str],
    store: StoreClient,
    ingredient_log: IngredientLog,
    added: list[str],
) -> None:
    """For each unfound item, prompt the user for a URL or let them skip."""
    print(
        f"\n⚠  The following {len(not_found)} item(s) could not be found "
        "automatically:\n"
    )
    for item in list(not_found):
        print(f"  • {item}")
        url = input(
            "    Enter product URL to add it manually "
            "(or press Enter to skip): "
        ).strip()
        if url:
            success = await store.add_to_cart_by_url(url, item)
            if success:
                ingredient_log.cache_item(item, url)
                added.append(item)
                not_found.remove(item)
            else:
                print(f"    ✗  Could not add '{item}' using the provided URL.")
        else:
            print(f"    – Skipping '{item}'.")


async def main() -> int:
    # ── load config ───────────────────────────────────────────────────────────
    try:
        config = Config()
    except EnvironmentError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 1

    # ── load ingredient cache ─────────────────────────────────────────────────
    ingredient_log = IngredientLog(config.ingredient_log_file)

    # ── fetch grocery list from Google Sheets ─────────────────────────────────
    log.info("Fetching grocery list from Google Sheets…")
    try:
        sheets = SheetsClient(config)
        groceries = sheets.get_grocery_list()
    except Exception as exc:
        print(f"Failed to read Google Sheet: {exc}", file=sys.stderr)
        return 1

    if not groceries:
        notify("Your grocery list is empty – nothing to add!", config)
        return 0

    log.info("Grocery list (%d items): %s", len(groceries), ", ".join(groceries))

    # ── open browser and log into store ──────────────────────────────────────
    not_found: list[str] = []
    added: list[str] = []

    try:
        async with StoreClient(config) as store:
            log.info("Logging into the grocery store…")
            await store.login()

            for item in groceries:
                await _process_ingredient(
                    item, store, ingredient_log, added, not_found
                )

            if not_found:
                await _handle_not_found(not_found, store, ingredient_log, added)

    except FileNotFoundError as exc:
        print(f"Store config error: {exc}", file=sys.stderr)
        return 1

    # ── save ingredient cache ─────────────────────────────────────────────────
    ingredient_log.save()

    # ── summary and alert ─────────────────────────────────────────────────────
    summary_lines = [f"✓ Added {len(added)} of {len(groceries)} item(s) to your cart."]
    if added:
        summary_lines.append("\nAdded:")
        summary_lines.extend(f"  • {i}" for i in added)
    if not_found:
        summary_lines.append("\nSkipped (not found):")
        summary_lines.extend(f"  • {i}" for i in not_found)
    summary_lines.append(
        "\nYour cart is ready – please review it and checkout when you're ready."
    )

    notify("\n".join(summary_lines), config)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

"""Playwright-based grocery store automation client.

The client is driven entirely by the CSS selectors defined in
``store_config.json`` (see ``store_config.json.example`` for the template).
This makes it store-agnostic: fill in the correct selectors for whichever
grocery website you use.

Usage (async context manager)::

    async with StoreClient(config) as store:
        await store.login()
        success, url = await store.search_and_add("whole milk")
"""

from __future__ import annotations

import logging
from typing import Optional

from playwright.async_api import (
    BrowserContext,
    Page,
    Playwright,
    async_playwright,
)

log = logging.getLogger(__name__)

# How long (ms) to wait for selectors before giving up
DEFAULT_TIMEOUT = 15_000


class StoreClient:
    """Async context manager that wraps a Playwright browser session."""

    def __init__(self, config) -> None:
        self._config = config
        self._store_cfg: dict = config.load_store_config()
        self._playwright: Optional[Playwright] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None

    # ── context manager ───────────────────────────────────────────────────────

    async def __aenter__(self) -> "StoreClient":
        self._playwright = await async_playwright().start()
        browser = await self._playwright.chromium.launch(headless=False)
        self._context = await browser.new_context()
        self._page = await self._context.new_page()
        return self

    async def __aexit__(self, *_) -> None:
        if self._context:
            await self._context.close()
        if self._playwright:
            await self._playwright.stop()

    # ── login ─────────────────────────────────────────────────────────────────

    async def login(self) -> None:
        """Navigate to the store's login page and authenticate."""
        login_cfg = self._store_cfg.get("login", {})
        page = self._page

        login_url = login_cfg.get("login_url") or self._config.store_url
        log.info("Navigating to login page: %s", login_url)
        await page.goto(login_url, wait_until="domcontentloaded")

        # Check if already logged in
        indicator = login_cfg.get("logged_in_indicator", "")
        if indicator:
            try:
                await page.wait_for_selector(indicator, timeout=3_000)
                log.info("Already logged in (indicator found).")
                return
            except Exception:
                pass

        # Fill credentials
        username_sel = login_cfg.get("username_selector", "input[type='email']")
        password_sel = login_cfg.get("password_selector", "input[type='password']")
        submit_sel = login_cfg.get("submit_selector", "button[type='submit']")

        await page.wait_for_selector(username_sel, timeout=DEFAULT_TIMEOUT)
        await page.fill(username_sel, self._config.store_username)
        await page.fill(password_sel, self._config.store_password)
        await page.click(submit_sel)

        # Wait for navigation / logged-in indicator
        if indicator:
            await page.wait_for_selector(indicator, timeout=DEFAULT_TIMEOUT)
        else:
            await page.wait_for_load_state("domcontentloaded")

        log.info("Logged in successfully.")

    # ── search & add ─────────────────────────────────────────────────────────

    async def search_and_add(self, ingredient: str) -> tuple[bool, Optional[str]]:
        """Search for *ingredient*, pick the first result, and add it to cart.

        Returns ``(success, product_url)`` where *product_url* is the URL of
        the product page (useful for caching) or ``None`` on failure.
        """
        search_cfg = self._store_cfg.get("search", {})
        product_cfg = self._store_cfg.get("product_page", {})
        page = self._page

        # ── navigate to search ────────────────────────────────────────────────
        url_template = search_cfg.get("search_url_template", "")
        if url_template:
            search_url = url_template.replace("{query}", ingredient.replace(" ", "+"))
            log.info("Searching via URL: %s", search_url)
            await page.goto(search_url, wait_until="domcontentloaded")
        else:
            search_box_sel = search_cfg.get(
                "search_box_selector",
                "input[type='search'], input[placeholder*='search' i]",
            )
            search_submit_sel = search_cfg.get("search_submit_selector", "")
            await page.goto(self._config.store_url, wait_until="domcontentloaded")
            await page.wait_for_selector(search_box_sel, timeout=DEFAULT_TIMEOUT)
            await page.fill(search_box_sel, ingredient)
            if search_submit_sel:
                await page.click(search_submit_sel)
            else:
                await page.keyboard.press("Enter")

        await page.wait_for_load_state("domcontentloaded")

        # ── check for no-results ──────────────────────────────────────────────
        no_results_sel = search_cfg.get("no_results_selector", "")
        if no_results_sel:
            try:
                await page.wait_for_selector(no_results_sel, timeout=3_000)
                log.warning("No results found for '%s'.", ingredient)
                return False, None
            except Exception:
                pass  # selector not found → results exist

        # ── click first result ────────────────────────────────────────────────
        result_sel = search_cfg.get("result_item_selector", "")
        if not result_sel:
            log.warning(
                "No 'result_item_selector' configured; cannot click search result."
            )
            return False, None

        try:
            await page.wait_for_selector(result_sel, timeout=DEFAULT_TIMEOUT)
        except Exception:
            log.warning("Search result selector timed out for '%s'.", ingredient)
            return False, None

        first_result = page.locator(result_sel).first
        result_url_attr = search_cfg.get("result_url_attribute", "href")

        # Try to get the product URL before clicking (for caching)
        product_url: Optional[str] = None
        try:
            product_url = await first_result.get_attribute(result_url_attr)
            if product_url and not product_url.startswith("http"):
                from urllib.parse import urljoin
                product_url = urljoin(self._config.store_url, product_url)
        except Exception:
            pass

        await first_result.click()
        await page.wait_for_load_state("domcontentloaded")

        if not product_url:
            product_url = page.url

        # ── add to cart ───────────────────────────────────────────────────────
        add_sel = product_cfg.get(
            "add_to_cart_selector",
            "button[aria-label*='add' i], button[id*='add-to-cart' i]",
        )
        success = await self._click_add_to_cart(add_sel, ingredient)
        return success, product_url if success else None

    async def add_to_cart_by_url(self, url: str, ingredient: str) -> bool:
        """Navigate directly to *url* and add the product to the cart."""
        product_cfg = self._store_cfg.get("product_page", {})
        page = self._page

        log.info("Adding '%s' from cached URL: %s", ingredient, url)
        await page.goto(url, wait_until="domcontentloaded")

        add_sel = product_cfg.get(
            "add_to_cart_selector",
            "button[aria-label*='add' i], button[id*='add-to-cart' i]",
        )
        return await self._click_add_to_cart(add_sel, ingredient)

    # ── helpers ───────────────────────────────────────────────────────────────

    async def _click_add_to_cart(self, selector: str, ingredient: str) -> bool:
        """Attempt to click the add-to-cart button identified by *selector*."""
        page = self._page
        try:
            await page.wait_for_selector(selector, timeout=DEFAULT_TIMEOUT)
            await page.click(selector)
            log.info("Added '%s' to cart.", ingredient)
            await page.wait_for_load_state("domcontentloaded", timeout=5_000)
            return True
        except Exception as exc:
            log.warning("Could not add '%s' to cart: %s", ingredient, exc)
            return False

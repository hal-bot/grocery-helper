# grocery-helper

This script reads your grocery list from a **Google Sheet**, opens your
**grocery store website** in a browser, and automatically adds every item to
your cart.  When it's done it alerts you so you can review the cart and check
out yourself.

---

## Features

- Reads ingredients from a Google Sheet (one item per row)
- Logs into the grocery store using your credentials
- Searches for each item and adds the first matching result to the cart
- **Ingredient cache** – stores product URLs so repeat shops are faster and more
  reliable
- **Unfound items** – prompts you to paste a product URL or skip the item
- **Never checks out** – leaves the final decision to you
- Optional desktop and/or email notification when the cart is ready

---

## Prerequisites

- Python 3.10+
- A Google Cloud project with the **Google Sheets API** and **Google Drive API**
  enabled, and a **service account** with a downloaded JSON key file
- The service account's email address must be given **Viewer** access to your
  Google Sheet
- Playwright browsers: run `playwright install chromium` after installing deps

---

## Setup

### 1. Clone and install dependencies

```bash
git clone https://github.com/hal-bot/grocery-helper.git
cd grocery-helper
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

### 2. Configure secrets

```bash
cp .env.example .env
```

Open `.env` and fill in:

| Variable | Description |
|---|---|
| `GOOGLE_CREDENTIALS_FILE` | Path to your service-account JSON key file |
| `GOOGLE_SHEET_ID` | The ID from your Google Sheet URL |
| `GOOGLE_SHEET_RANGE` | Sheet range containing ingredient names (default `Sheet1!A:A`) |
| `STORE_URL` | Homepage URL of your grocery store |
| `STORE_USERNAME` | Your store login email |
| `STORE_PASSWORD` | Your store login password |
| `INGREDIENT_LOG_FILE` | Where to save the ingredient cache (default `ingredient_log.json`) |
| `STORE_CONFIG_FILE` | Path to the store selector config (default `store_config.json`) |
| `NOTIFY_EMAIL` | *(optional)* Email address to receive a completion alert |

> **Important:** `.env`, `credentials.json`, `ingredient_log.json`, and
> `store_config.json` are all listed in `.gitignore` and will never be
> committed.

### 3. Configure store selectors

```bash
cp store_config.json.example store_config.json
```

Open `store_config.json` and fill in the CSS selectors for your grocery store.
You can find these using your browser's Developer Tools (right-click → Inspect).

Key fields:

| Field | Description |
|---|---|
| `login.login_url` | Direct URL of the login page |
| `login.username_selector` | CSS selector for the username/email input |
| `login.password_selector` | CSS selector for the password input |
| `login.submit_selector` | CSS selector for the login button |
| `login.logged_in_indicator` | CSS selector visible only when logged in |
| `search.search_url_template` | *(optional)* URL template, e.g. `https://store.com/search?q={query}` |
| `search.search_box_selector` | CSS selector for the search input |
| `search.result_item_selector` | CSS selector for individual search results |
| `product_page.add_to_cart_selector` | CSS selector for the "Add to cart" button |

### 4. Set up your Google Sheet

Create a sheet with ingredient names in column A, one per row.  Share it with
your service-account email (Viewer access is sufficient).

---

## Usage

```bash
python grocery_helper.py
```

The script will:

1. Read the grocery list from your Google Sheet
2. Open a Chromium browser window (visible, so you can watch)
3. Log into the store
4. Add each item to the cart (using the cache when possible)
5. Prompt you for a URL for any item it couldn't find automatically
6. Save the updated ingredient cache
7. Print a summary and alert you that the cart is ready

Review the cart in the browser and check out when you're ready.

---

## Ingredient Cache

The ingredient cache (`ingredient_log.json` by default) maps ingredient names
to product URLs.  On subsequent runs the script goes directly to the cached
URL, skipping the search step.  This makes repeat shops faster and more
reliable.

The file is excluded from git to keep your store URLs private.

---

## Security Notes

- `.env` and `credentials.json` are in `.gitignore` — never commit them.
- `ingredient_log.json` and `store_config.json` are also excluded.
- The script never calls any checkout or payment endpoint.

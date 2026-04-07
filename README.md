# grocery-helper

This script reads your grocery list from a **Google Doc**, opens your grocery
store website in a browser, and automatically adds every item to your cart.
When it's done it alerts you so you can review the cart and check out yourself.

---

## Features

- Reads ingredients from a Google Doc (one item per line or as a bulleted list)
- Logs into the grocery store using your credentials
- Searches for each item and adds the first matching result to the cart
- **Ingredient cache** – stores product URLs so repeat shops are faster and more reliable
- **Unfound items** – prompts you to paste a product URL or skip the item
- **Never checks out** – leaves the final decision to you
- Optional desktop and/or email notification when the cart is ready

---

## How It Works

```
Google Doc  ──►  grocery_helper.py  ──►  Grocery store website
(ingredient list)   (automation)         (adds to cart, stops there)
```

1. The script authenticates to Google using a **service account** key file
   (never your personal Google password).
2. It reads every non-blank line from your Google Doc as an ingredient name.
3. A Chromium browser window opens.  The script logs into the grocery store
   using the credentials you supply in `.env`.
4. For each ingredient it searches the store and adds the first result to the
   cart.  Previously-found products are looked up directly from a local JSON
   cache, skipping the search entirely.
5. Any item that cannot be found automatically is listed, and you are prompted
   to paste a product URL or skip it.
6. The cache is saved, a summary is printed, and you receive an alert.
7. **You** review the cart and check out — the script never does this for you.

---

## Prerequisites

- Python 3.10 or later
- A Google Cloud project with the **Google Docs API** and **Google Drive API**
  enabled, plus a **service account** JSON key file (see below)
- Playwright Chromium browser: `playwright install chromium`

---

## Setup

### 1 · Clone and create a virtual environment

```bash
git clone https://github.com/hal-bot/grocery-helper.git
cd grocery-helper
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

---

### 2 · Create a Google Cloud service account

A service account lets the script read your Google Doc **without** ever asking
for your personal Google username or password.

1. Go to [console.cloud.google.com](https://console.cloud.google.com) and
   create (or select) a project.
2. Enable the **Google Docs API** and **Google Drive API**:
   - Navigation menu → *APIs & Services* → *Enable APIs and Services*
   - Search for and enable each API.
3. Create a service account:
   - *APIs & Services* → *Credentials* → *Create Credentials* →
     *Service Account*
   - Give it any name (e.g. `grocery-helper`).
   - No special roles are required — click *Done*.
4. Download a JSON key:
   - Click the service account you just created → *Keys* tab →
     *Add Key* → *Create new key* → **JSON** → *Create*
   - A `.json` file downloads automatically.  Move it into this project
     directory (e.g. `credentials.json`).
5. Share your Google Doc with the service account:
   - Open your grocery doc in Google Docs.
   - Click *Share* and add the service account's email address (it looks like
     `grocery-helper@your-project.iam.gserviceaccount.com`).
   - **Viewer** access is sufficient — the script never writes to the doc.

---

### 3 · Set up the Google Doc

Create a Google Doc with one ingredient per line, for example:

```
Whole milk
Eggs
Sourdough bread
Cheddar cheese
```

Blank lines and common header words (`Grocery List`, `Ingredients`, etc.) are
skipped automatically.  Copy the document ID from the URL:

```
https://docs.google.com/document/d/<DOC_ID>/edit
                                    ^^^^^^^^
```

---

### 4 · Configure secrets

```bash
cp .env.example .env
```

Open `.env` in a text editor and fill in every value:

| Variable | Description |
|---|---|
| `GOOGLE_CREDENTIALS_FILE` | Path to the service-account JSON key file |
| `GOOGLE_DOC_ID` | The document ID from your Google Doc URL |
| `STORE_URL` | Homepage URL of your grocery store |
| `STORE_USERNAME` | Your store login email / username |
| `STORE_PASSWORD` | Your store login password |
| `INGREDIENT_LOG_FILE` | Where to save the ingredient cache (default `ingredient_log.json`) |
| `STORE_CONFIG_FILE` | Path to the store selector config (default `store_config.json`) |
| `NOTIFY_EMAIL` | *(optional)* Email address to receive a completion alert |
| `SMTP_HOST` | *(optional)* SMTP server for email alerts (default `smtp.gmail.com`) |
| `SMTP_PORT` | *(optional)* SMTP port (default `587`) |
| `SMTP_USER` | *(optional)* SMTP login username |
| `SMTP_PASS` | *(optional)* SMTP login password |

> **Security:** `.env` is listed in `.gitignore` and will **never** be
> committed.  Treat it like a password file — do not share it or check it in.

---

### 5 · Configure store selectors

```bash
cp store_config.json.example store_config.json
```

Open `store_config.json` and fill in the CSS selectors for your grocery
store's HTML.  You can find selectors using your browser's Developer Tools
(right-click an element → *Inspect*).

Key fields:

| Field | Description |
|---|---|
| `login.login_url` | Direct URL of the store's login page |
| `login.username_selector` | CSS selector for the username/email input |
| `login.password_selector` | CSS selector for the password input |
| `login.submit_selector` | CSS selector for the login/submit button |
| `login.logged_in_indicator` | CSS selector only present after a successful login |
| `search.search_url_template` | *(optional)* e.g. `https://store.com/search?q={query}` |
| `search.search_box_selector` | CSS selector for the search box |
| `search.result_item_selector` | CSS selector for individual search result items |
| `product_page.add_to_cart_selector` | CSS selector for the "Add to cart" button |

`store_config.json` is also listed in `.gitignore` so your store's URL and
selector details are kept private.

---

## Usage

```bash
python grocery_helper.py
```

The script will:

1. Read the grocery list from your Google Doc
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
to product URLs.  On subsequent runs the script navigates directly to the
cached URL, skipping the search step entirely.  This makes repeat shops
faster and more reliable.

The cache file is excluded from git to keep your store product URLs private.

---

## Security Summary

| What | How it's protected |
|---|---|
| Google credentials JSON | Listed in `.gitignore`; never committed |
| `.env` (all secrets) | Listed in `.gitignore`; never committed |
| `store_config.json` | Listed in `.gitignore`; never committed |
| `ingredient_log.json` | Listed in `.gitignore`; never committed |
| Google Doc content | Read-only, via service account (not your personal login) |
| Store password | Stored only in `.env` on your local machine |
| Checkout | **The script never checks out** — no payment data is ever sent |

**Best practices:**
- Keep `credentials.json` and `.env` outside version control at all times.
- Use a strong, unique password for your grocery store account.
- If you use Gmail for SMTP alerts, create an [App Password](https://myaccount.google.com/apppasswords) rather than using your main Google password.
- Revoke the service account key if you ever believe it has been compromised (Google Cloud console → Service Accounts → Keys → Delete).

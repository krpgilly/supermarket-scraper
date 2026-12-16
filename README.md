# Tesco vs Sainsbury's Price Scraper

A Python project that scrapes selected Tesco and Sainsbury's grocery categories and stores price observations in SQLite. It currently focuses on dairy and chilled essentials, recording displayed prices, unit prices, and parsed values for like-unit comparisons.

> Note: this is a scraper prototype rather than a general-purpose grocery platform. It currently targets a narrow set of product categories, uses fixed website selectors, and depends on live supermarket page structure remaining compatible.

## What It Does

Run `main.py` with a store argument to:

1. Create the `stores`, `products`, and `prices` tables in `products.db` if needed.
2. Select the store's configured category URLs.
3. Collect product cards and save their product and price data.

The URL lists are `SAINSBURYS_URLS` and `TESCO_URLS` in `config.py`. Both scrapers use Selenium with Chrome; `webdriver-manager` obtains ChromeDriver. Site changes or access restrictions may prevent a scrape from succeeding.

If a scraper times out waiting for product cards, it returns an empty list and the pipeline continues; products are inserted only when results are returned.

### Category scraping and pagination

`main.py` scrapes category listings, not individual product pages. It collects available price and unit-price fields from product cards and passes them to the database insert functions.

Pagination is handled by `scrapers/paging.py`: Sainsbury's adds `/opt/page:<number>`, while Tesco adds a `page` query parameter after `sortBy=relevance`. Runs are capped at four Sainsbury's pages and six Tesco pages, and stop earlier if a page is empty or contains no new product names. Names prevent duplicates across overlapping pages. After a page with new products, the scraper waits a random 15–25 seconds.

To reduce Akamai access-denied blocking, Tesco uses a fresh Chrome driver for each page and closes it afterward. Sainsbury's shares one driver across its category URLs. When scraping multiple Tesco categories, `main.py` waits a random 30–60 seconds between categories.

## Data Collected

Products are keyed by name. Each scrape can add a price row with the displayed price and unit-price text, parsed unit value and type, available deal fields, timestamp, and references to the store and product.

The unit parser supports `kg`, `100g`, `ltr`/`litre`, `100ml`, and `ea`/`each`, normalizing values to per `100g`, per `100ml`, or per item. Products are comparable only when their unit types match.

Sainsbury's scraper extracts deal price and deal unit-price values when the product card exposes them. The Tesco scraper currently returns a promotional text field, but `main.py`/`insert_price()` do not store that text or populate Tesco deal-price fields.

The database retains raw price strings as well as parsed values:

```sql
CREATE TABLE prices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    store_id INTEGER,
    product_id INTEGER,
    raw_price TEXT,
    raw_unit_price TEXT,
    unit_value REAL,
    unit_type TEXT,
    deal_price TEXT,
    raw_deal_unit_price TEXT,
    deal_unit_value REAL,
    deal_unit_type TEXT,
    has_deal INTEGER,
    scraped_at TEXT
);
```

A price row is added only when its price, unit-price, or deal data differs from the latest row for that store and product. Unchanged observations do not create duplicates; existing rows are not overwritten. Products with different names remain separate and are not matched across stores during scraping.

### Product Matching – Current Status

Compare the latest stored Tesco and Sainsbury's records with `python main.py compare`. Matching is handled by `database.compare`; `database.exports` writes the report. The comparison:

- Loads the newest stored row for each store and product.
- Cleans product names by removing common supermarket and British qualifiers and product quantities.
- Uses RapidFuzz `token_sort_ratio` matching to find the closest Sainsbury's name for each Tesco name.
- Only compares names within the same normalized unit type.
- Filters `each`-priced products by detected pack size, such as 6 or 12 eggs, before fuzzy matching.
- Requires matching variant qualifiers, such as `mature`, `mild`, `organic`, or `large`, to remain consistent.
- Keeps matches with a similarity score of at least 70.
- Exports ranked candidates and a Tesco/Sainsbury's "cheaper" result to `database/compared.txt` using `database.exports`.
- Also exports the comparison rows as `database/comparison.csv` when you run `python database/compare.py`.

`python main.py compare` writes the text report only. Run `python database/compare.py` to write both the text report and CSV.

The output is a list of candidate matches, not a manually verified product mapping. Scores and unit values should be checked before relying on a match. Matching is also limited to names with comparable `unit_type` values, and the script compares normalized unit values rather than `raw_price` or deal prices.

**Current pipeline:** Data extraction → Data cleaning → Fuzzy candidate matching → Price comparison → Text output.

**Planned pipeline:** Match validation → JSON export → FastAPI/dashboard.

## Setup and Running

### Prerequisites

- Python and pip
- Google Chrome

### 1. Create and activate a virtual environment

```bash
python -m venv .venv
```

On Windows:

```powershell
.venv\Scripts\Activate.ps1
```

On macOS/Linux:

```bash
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the scraper

Run commands from the project root. The store argument is required:

```bash
python main.py sainsburys
python main.py tesco
```

The Sainsbury's command scrapes every URL in `SAINSBURYS_URLS`. The Tesco command, without `--category`, scrapes every URL in `TESCO_URLS`. Use the zero-based `--category` index to run one Tesco URL by itself:

```bash
python main.py tesco --category 0
python main.py tesco --category 1
python main.py tesco --category 2
```

The category indexes correspond to the order of the URLs in `config.py`:

| Store | Index | Category |
| --- | ---: | --- |
| Sainsbury's | — | Dairy and chilled essentials (all configured Sainsbury's URLs) |
| Tesco | 0 | Milk, butter, and eggs |
| Tesco | 1 | Cheese |
| Tesco | 2 | Yogurts |

`--category` applies to Tesco; Sainsbury's runs all configured Sainsbury's URLs. To change the categories or add another category URL, edit the corresponding list in `config.py`. Sainsbury's category URLs are paged by adding `/opt/page:<number>`; Tesco category URLs are paged by adding a `page` query parameter.

The database is created automatically in the project root as `products.db`. To initialize it without scraping:

```bash
python -m database.db
```

### Compare the latest stored prices

After scraping both stores, run:

```bash
python main.py compare
```

The script reads the latest observation for each store/product pair and writes candidate matches to `database/compared.txt`, including match scores, normalized unit values and types, and the cheaper store by unit value. To also create `database/comparison.csv`, run:

```bash
python database/compare.py
```

The CSV contains the candidate products, displayed and raw unit prices, normalized unit values, price difference and percentage difference, cheaper store, and match score.

## Project Structure

```text
database/
  db.py                       # SQLite schema and insert functions
  filters.py                  # Dairy-product name filtering
  normalize.py                # Unit-price parsing and normalization
  compare.py                  # RapidFuzz matching and latest-price comparison
  exports.py                  # Writes comparison results to a text report
  compared.txt                # Generated comparison candidates (created by database/exports.py)
  comparison.csv              # Generated comparison data (created by python database/compare.py)

config.py                     # Configured Sainsbury's and Tesco category URL lists

scrapers/
  find_price.py               # Fallback helpers used by the individual-product scrapers
  paging.py                   # Category pagination and store-specific URL builders
  sainsburys_scraper_cat.py   # Sainsbury's category scraper used by main.py
  sainsburys_scraper_sing.py  # Individual Sainsbury's product scraper
  tesco_scraper_cat.py        # Tesco category scraper used by main.py
  tesco_scraper.py            # Individual Tesco product scraper

root-level helper scripts:
  check_db.py                 # Quick database checks
  check_filter.py             # Quick filter validation
  check_filters.py            # Batch filter checks
  script.py                   # Helper/experimentation script
  groups.txt                  # Supporting grouping data

tests/
  test_database.py            # Database insert behavior
  test_filters.py             # Dairy-product filter behavior
  test_matching.py            # Egg pack-size matching behavior
  test_normalize.py           # Price and unit parsing behavior
  test_selector.py            # Checks example selector definitions

main.py                       # Selects store/category scrapers and saves their results
requirements.txt              # Python dependencies
products.db                  # SQLite database created at runtime in the project root
```

## Testing

Run the tests from the project root:

```bash
python -m pytest tests/ -v
```

Tests cover database inserts, supported price and unit formats, egg pack-size matching, and example selector strings. Selector tests do not validate the live selectors against supermarket pages.

## Troubleshooting

- Chrome or ChromeDriver not found: install Google Chrome and ensure the browser is available on the system path; `webdriver-manager` will download ChromeDriver automatically.
- Tesco returns no products or intermittent empty results: the site may be blocking the session. A fresh browser instance is used for each Tesco page to reduce this.
- Empty or unexpected product data: the scraper depends on live HTML structure remaining compatible with the configured selectors. Small site updates can break extraction.
- Product filtering seems too aggressive: the project currently keeps only dairy-related product names via `database.filters.is_dairy()`, so non-dairy categories will be skipped.
- To check that products were inserted, run `python -c "import sqlite3; conn = sqlite3.connect('products.db'); print(conn.execute('SELECT COUNT(*) FROM products').fetchone()[0])"`.

## Planned JSON API

The next step could be a JSON API that exposes the collected and normalized data:

This would let you:

- return product comparison data as JSON
- query prices across both stores for one item
- see historical price changes over time

JSON would be easier for scripts, apps, and websites to consume than SQLite directly. Keeping the API separate also lets the scraper focus on collection, while leaving room for a frontend or product tracker later.

An example of the kind of output we want:

```bash
GET /api/compare?product=brie&store=sainsburys,tesco
→ {
    "product": "brie",
    "results": [
      {"store": "sainsburys", "price_per_100g": 0.82, "scraped_at": "2026-08-14T10:30:00"},
      {"store": "tesco", "price_per_100g": 0.95, "scraped_at": "2026-08-14T10:30:00"}
    ]
  }
```

## Current Limitations and Possible Next Steps

- The category URLs and selectors are fixed in the scraper modules.
- A scrape depends on Chrome being available, the sites being reachable, and their page markup remaining compatible with the selectors.
- Fuzzy product matches are candidates only; `database/compare.py` does not manually validate that names refer to the same product or account for every brand, size, and product-variant difference.
- `database/compare.py` compares normalized unit values and ignores display price, deal price, and promotion text; it only compares Tesco and Sainsbury's rows whose unit types match.
- Tesco promotional text is scraped but is not currently stored in the database.
- Each run adds price history, but there is no query interface or scheduled scraper.

A future JSON API or dashboard could expose historical prices and compare validated product matches.

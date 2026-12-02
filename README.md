# Tesco vs Sainsbury's Price Scraper

A Python project that scrapes selected grocery category pages from Tesco and Sainsbury's and stores price observations in a local SQLite database. The current implementation is intentionally focused on dairy and chilled essentials and keeps the displayed retail prices, unit prices, and parsed unit values so products can be compared using a common unit where possible.

> Note: this is a scraper prototype rather than a general-purpose grocery platform. It currently targets a narrow set of product categories, uses fixed website selectors, and depends on live supermarket page structure remaining compatible.

## What It Does

Running `main.py` with a store argument performs these steps:

1. Creates the `stores`, `products`, and `prices` tables in `products.db` if they do not already exist.
2. Selects the configured category URL or URLs for that store.
3. Opens each category page, collects its product cards, and saves the returned products and price data.

The category URL lists are defined in `config.py` as `SAINSBURYS_URLS` and `TESCO_URLS`. Both scrapers use Selenium to drive Chrome and `webdriver-manager` to obtain ChromeDriver. The page structure and selectors are specific to the current supermarket websites, so website changes or access restrictions can prevent a scrape from succeeding.

If a scraper times out waiting for product cards, it returns an empty list and the pipeline continues to the next store. Products are only inserted when the scraper returns results.

### Category scraping and pagination

The current `main.py` workflow scrapes the selected category listing pages rather than visiting individual product pages. It reads the product cards from each page, collects the available price and unit-price fields, and passes the products to the database insert functions.

Pagination is handled by `scrapers/paging.py`. The Sainsbury's URL builder adds `/opt/page:<number>` for pages after the first. The Tesco URL builder adds a `page` query parameter after `sortBy=relevance`. In the current code, Sainsbury's runs cap at four pages and Tesco runs cap at six pages, although either scraper will stop earlier if no new products are found. Paging stops early when a page returns no products or contains no product names that have not already been collected. Product names are used to avoid adding the same products from overlapping pages twice. After each page with new products, the scraper waits for a random 15 to 25 seconds before continuing.

Tesco has an additional Akamai-related workaround: instead of reusing the same browser session across pages, the scraper creates a fresh Chrome driver for each Tesco page and closes it after that page is scraped. This is the path used by `main.py` to reduce the access-denied blocking encountered when paging Tesco with a reused session. Sainsbury's continues to use a shared driver for its category URLs. When scraping multiple Tesco categories, `main.py` waits for a random 30 to 60 seconds between categories.

## Data Collected

Each product record is keyed by its name. Each scrape can add a price row containing the displayed retail price and unit-price text, the parsed unit value and type, available deal fields, and the scrape timestamp. The database schema also stores a reference to the store and product.

The unit parser supports unit prices per `kg`, `100g`, `ltr`/`litre`, `100ml`, and `ea`/`each`. It converts these to comparable values per `100g`, per `100ml`, or per item, and records the corresponding unit type. Not every product can therefore be compared directly: the unit types must match.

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

A new price row is added only when its stored price, unit-price, or deal data differs from the latest row for that store and product. Unchanged observations do not create duplicate history rows; existing rows are not overwritten, and equivalent products are not matched across stores. Products with different names are stored as separate products.

### Product Matching – Current Status

The latest scraped Tesco and Sainsbury's records can now be compared through
`python main.py compare`, which uses `database.compare` for matching and
`database.exports` for report output. It:

- Loads the newest stored row for each store and product.
- Cleans product names by removing common supermarket and British qualifiers and product quantities.
- Uses RapidFuzz `token_sort_ratio` matching to find the closest Sainsbury's name for each Tesco name.
- Only compares names within the same normalized unit type.
- Filters `each`-priced products by detected pack size, such as 6 or 12 eggs, before fuzzy matching.
- Requires matching variant qualifiers, such as `mature`, `mild`, `organic`, or `large`, to remain consistent.
- Keeps matches with a similarity score of at least 70.
- Exports ranked candidates and a Tesco/Sainsbury's "cheaper" result to `database/compared.txt` using `database.exports`.

You can also run `python database/compare.py` directly; it runs the matching
and export steps together.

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

After both stores have been scraped, run the comparison through the main entry point:

```bash
python main.py compare
```

The script reads the latest price observation for each store/product pair from `products.db` and writes a candidate comparison report to `database/compared.txt`. The report includes the fuzzy-match score, normalized unit values and types, and which store is cheaper by normalized unit value.

## Project Structure

```text
database/
  db.py                       # SQLite schema and insert functions
  filters.py                  # Dairy-product name filtering
  normalize.py                # Unit-price parsing and normalization
  compare.py                  # RapidFuzz matching and latest-price comparison
  exports.py                  # Writes comparison results to a text report
  compared.txt                # Generated comparison candidates (created by database/exports.py)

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

The database tests check that store, product, and price records are inserted. The normalization tests cover supported price and unit formats. The selector tests validate example selector strings; they do not verify the live selectors used by the category scrapers or test them against supermarket pages.
The matching test checks that an eggs candidate is selected only when the Tesco and Sainsbury's pack sizes match.

## Troubleshooting

A few common issues are worth knowing before the first run:

- Chrome or ChromeDriver not found: install Google Chrome and ensure the browser is available on the system path; `webdriver-manager` will download ChromeDriver automatically.
- Tesco returns no products or intermittent empty results: the supermarket may be blocking the browser session. The project already retries with fresh browser instances for each Tesco page to reduce this problem.
- Empty or unexpected product data: the scraper depends on live HTML structure remaining compatible with the configured selectors. Small site updates can break extraction.
- Product filtering seems too aggressive: the project currently keeps only dairy-related product names via `database.filters.is_dairy()`, so non-dairy categories will be skipped.

## Planned JSON API

The basic idea behind the project is still the same: collect prices from supermarkets, normalize them, and make the comparison easy to use.

The next useful step is a simple JSON API that exposes the saved data in a clean format.

This would let you:

- return product comparison data as JSON
- query prices across both stores for one item
- see historical price changes over time

Why this is a good next step:

1. **Accessibility**: JSON is easier for scripts, apps, and websites to consume than reading SQLite directly.
2. **Separation**: the scraper can keep doing its job while the API simply serves the stored results.
3. **Extensibility**: once the data is in JSON, it is easier to build a small frontend or a more advanced product tracker later.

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

This is still a future step, but it fits the same project scope: the scraper gathers the numbers, the database stores them, and the API would just make them easier to use.

## Current Limitations and Possible Next Steps

- The category URLs and selectors are fixed in the scraper modules.
- A scrape depends on Chrome being available, the sites being reachable, and their page markup remaining compatible with the selectors.
- Fuzzy product matches are candidates only; `database/compare.py` does not manually validate that names refer to the same product or account for every brand, size, and product-variant difference.
- `database/compare.py` compares normalized unit values and ignores display price, deal price, and promotion text; it only compares Tesco and Sainsbury's rows whose unit types match.
- Tesco promotional text is scraped but is not currently stored in the database.
- Each run adds price history, but there is no query interface or scheduled scraper.

A future JSON API or small dashboard could expose historical prices and compare products after product matching is added.

## Helpful follow-up notes

A few practical things are worth keeping in mind when running the scraper for the first time:

- ChromeDriver is downloaded automatically with `webdriver-manager`, but Google Chrome still needs to be installed and available to the system.
- If Tesco starts returning empty results, it often means the site blocked a browser session; the project deliberately creates a fresh driver for each Tesco page to reduce that problem.
- To quickly inspect the database without opening a SQLite client, you can run:

```bash
python -c "import sqlite3; conn = sqlite3.connect('products.db'); print(conn.execute('SELECT COUNT(*) FROM products').fetchone()[0])"
```

This gives a quick sanity check that products are being inserted after a scrape.

## Database and tests

The scraper writes its results to a local SQLite database named `products.db` in the project root. The database schema creates separate `stores`, `products`, and `prices` tables so each scrape can keep a historical record of price observations alongside the supermarket and product metadata.

The project also includes a small pytest suite to validate the database inserts and the unit/price parsing logic. Run the full test set from the project root with:

```bash
python -m pytest tests/ -v
```

The tests cover:

- database inserts for stores, products, and prices
- supported price and unit parsing formats
- selector examples used in the scraper configuration

This keeps the project easy to validate while still allowing new scraping logic to be checked against the existing database behavior.

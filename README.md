# AI Product Scraper

A Python pipeline that scrapes product listings and details from [Books to Scrape](https://books.toscrape.com/), enriches each product with an AI-generated summary, category, and keywords using the **Groq API**, and exports the results to CSV and JSON.

## Project Structure

```text
AI product Scraper/
├── main.py              # Entry point: orchestrates scraping, AI processing, and export
├── api.py               # Simple FastAPI server (/health, /products, /scrape)
├── scraper/
│   └── scraper.py       # Web scraper using requests + BeautifulSoup
├── ai/
│   └── processor.py     # AI enrichment using Groq Chat Completions API (JSON mode)
├── requirements.txt     # Python dependencies
├── .env.example         # Environment variable template
├── .gitignore           # Excludes secrets (.env), generated data, and caches
└── data/                # Generated output (sample processed files tracked; raw_products.csv gitignored)
    ├── raw_products.csv
    ├── processed_products.csv
    └── processed_products.json
```

## Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/r1-abdelgwad/AI-Product-Scraper.git
   cd AI-Product-Scraper
   ```

2. **Create and activate a virtual environment** (recommended)
   ```bash
   python -m venv .venv
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   # macOS / Linux
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure your API key**
   Copy `.env.example` to `.env` and add your Groq API key:
   ```bash
   copy .env.example .env   # Windows
   # or: cp .env.example .env
   ```
   ```env
   GROQ_API_KEY=your_api_key_here
   ```

## Execution

Run the full pipeline (scrape → AI process → save CSV & JSON):
```bash
python main.py
```

Outputs are saved in `data/`:
- `data/raw_products.csv` — Raw scraped product records.
- `data/processed_products.csv` — Combined data with `keywords` formatted as a comma-separated string.
- `data/processed_products.json` — Combined data with `keywords` preserved as a JSON array.

You can also run the scraper standalone to generate only `data/raw_products.csv`:
```bash
python scraper/scraper.py
```

### Run as a Simple API (FastAPI)

Start the server:
```bash
uvicorn api:app --reload
```

Interactive API docs will be available at `http://127.0.0.1:8000/docs`.

Available endpoints:
- `GET /health` — Check if the API is running.
- `GET /products` — Return processed products from `data/processed_products.json`.
- `POST /scrape?limit=5` — Trigger scraping + AI enrichment (1–50 products), save outputs to `data/`, and return the JSON result.

---

## Design Decisions

### Why This Scraping Approach?
- The target site (`books.toscrape.com`) serves static HTML, so **`requests` + `BeautifulSoup`** is fast, lightweight, and avoids the overhead of headless browsers (like Selenium or Playwright).
- The scraper follows pagination links (`li.next a`), visits each product's detail page to collect its full description and breadcrumb category, sets explicit UTF-8 encoding (`response.encoding = "utf-8"`) to prevent garbled currency symbols, uses a custom `User-Agent` header with timeouts, and adds polite delays (`time.sleep`) between requests.

### Retry Handling & Logging
- **HTTP retries:** `scraper/scraper.py` uses a `requests.Session` configured with `urllib3.util.retry.Retry` (3 retries, exponential backoff, retrying on `429, 500, 502, 503, 504`).
- **AI API retries:** `ai/processor.py` retries failed Groq API calls and JSON parsing errors up to 3 times with exponential backoff (`1s`, `2s`, `4s`) before falling back to empty values.
- **Structured logging:** `main.py` configures Python's `logging` module with timestamp, level, module name, and message across the pipeline so progress, retries, and failures are easy to trace.

### How Missing Data Is Handled
- **Optional HTML elements:** Missing price, rating, description, or breadcrumb category values safely default to `None` instead of crashing.
- **Network failures:** Listing-page requests are wrapped in `try/except requests.RequestException` so the scraper exits gracefully with whatever data was collected so far; detail-page failures simply set `description` and `category` to `None`.
- **Empty & duplicate results:** Duplicates are removed by product URL (`drop_duplicates(subset=["url"])`) only when the DataFrame is non-empty, and `main.py` stops early if no products are scraped.
- **AI output & errors:** Missing `GROQ_API_KEY` raises a clear startup error. During processing, JSON fields are read with `.get(...)` (defaulting `keywords` to `[]`), and any per-product API or parsing failure is logged while returning fallback `None`/`[]` values so the rest of the batch continues.

### Which AI Model / API Is Used and Why?
- **Provider:** **Groq API** (`groq` Python SDK) — chosen for very low-latency inference, simple OpenAI-compatible Chat Completions usage, and accessible rate limits for prototyping.
- **Model:** **`openai/gpt-oss-20b`** — lightweight and fast for structured text enrichment tasks (short summary, single category, and 3–5 keywords) without unnecessary cost or latency.
- **Structured output:** Uses `response_format={"type": "json_object"}` along with explicit prompt instructions not to invent specs, ensuring reliable JSON parsing and grounded results.

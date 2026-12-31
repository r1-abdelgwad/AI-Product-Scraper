import json
import logging
import os
import time

import pandas as pd
from fastapi import FastAPI, HTTPException, Query

from ai.processor import process_product
from scraper.scraper import scrape_products


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Product Scraper API",
    description="Simple API to view processed products and trigger scraping + AI enrichment.",
)

RAW_CSV = "data/raw_products.csv"
PROCESSED_CSV = "data/processed_products.csv"
PROCESSED_JSON = "data/processed_products.json"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/products")
def get_products():
    if not os.path.exists(PROCESSED_JSON):
        raise HTTPException(
            status_code=404,
            detail="No processed products found. Run POST /scrape or python main.py first.",
        )

    with open(PROCESSED_JSON, "r", encoding="utf-8") as file:
        return json.load(file)


@app.post("/scrape")
def run_scrape(limit: int = Query(default=5, ge=1, le=50)):
    os.makedirs("data", exist_ok=True)
    logger.info("API scrape triggered with limit=%d", limit)

    df = scrape_products(limit=limit)
    if df.empty:
        raise HTTPException(status_code=502, detail="No products were collected.")

    df.to_csv(RAW_CSV, index=False, encoding="utf-8-sig")

    ai_results = []
    for _, product in df.iterrows():
        ai_results.append(process_product(product.to_dict()))
        time.sleep(0.5)

    final_df = pd.concat(
        [df.reset_index(drop=True), pd.DataFrame(ai_results)],
        axis=1,
    )

    csv_df = final_df.copy()
    csv_df["keywords"] = csv_df["keywords"].apply(
        lambda x: ", ".join(x) if isinstance(x, list) else x
    )
    csv_df.to_csv(PROCESSED_CSV, index=False, encoding="utf-8-sig")

    final_df.to_json(
        PROCESSED_JSON,
        orient="records",
        indent=4,
        force_ascii=False,
    )

    with open(PROCESSED_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)

    logger.info("API scrape completed: %d products saved.", len(records))
    return {"count": len(records), "products": records}

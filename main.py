import logging
import os
import time
import pandas as pd

from scraper.scraper import scrape_products
from ai.processor import process_product


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main():

    os.makedirs("data", exist_ok=True)

    # Step 1: Scrape products
    logger.info("Starting web scraping...")

    df = scrape_products(limit=20)

    if df.empty:
        logger.warning("No products were collected.")
        return

    df.to_csv(
        "data/raw_products.csv",
        index=False,
        encoding="utf-8-sig"
    )

    logger.info("Collected %d products.", len(df))

    # Step 2: AI Processing
    logger.info("Starting AI processing...")

    ai_results = []

    for _, product in df.iterrows():

        result = process_product(
            product.to_dict()
        )

        ai_results.append(result)
        time.sleep(0.5)

    # Step 3: Merge original and AI data
    ai_df = pd.DataFrame(ai_results)

    final_df = pd.concat(
        [df.reset_index(drop=True), ai_df],
        axis=1
    )

    # Step 4: Save final output
    csv_df = final_df.copy()
    csv_df["keywords"] = csv_df["keywords"].apply(
        lambda x: ", ".join(x) if isinstance(x, list) else x
    )

    csv_df.to_csv(
        "data/processed_products.csv",
        index=False,
        encoding="utf-8-sig"
    )

    final_df.to_json(
        "data/processed_products.json",
        orient="records",
        indent=4,
        force_ascii=False
    )

    logger.info("AI processing completed!")
    logger.info("Output saved successfully.")


if __name__ == "__main__":
    main()

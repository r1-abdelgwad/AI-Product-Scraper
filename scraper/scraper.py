
import logging
import os
import time

import pandas as pd
import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib.parse import urljoin
from urllib3.util.retry import Retry


BASE_URL = "https://books.toscrape.com/"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; ProductResearchBot/1.0)"
}

logger = logging.getLogger(__name__)


def create_session(retries=3, backoff_factor=1.0):
    session = requests.Session()
    retry_strategy = Retry(
        total=retries,
        backoff_factor=backoff_factor,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    session.headers.update(HEADERS)
    return session


def get_soup(url, session=None):
    requester = session or requests
    response = requester.get(url, timeout=15)
    response.raise_for_status()
    response.encoding = "utf-8"
    return BeautifulSoup(response.text, "html.parser")


def get_rating(product):
    rating_element = product.select_one("p.star-rating")

    if rating_element:
        classes = rating_element.get("class", [])
        ratings = {
            "One": 1,
            "Two": 2,
            "Three": 3,
            "Four": 4,
            "Five": 5
        }

        for word, value in ratings.items():
            if word in classes:
                return value

    return None


def scrape_products(limit=20):
    products = []
    current_url = BASE_URL
    session = create_session()

    while current_url and len(products) < limit:

        try:
            logger.info("Fetching listing page: %s", current_url)
            soup = get_soup(current_url, session=session)
        except requests.RequestException as error:
            logger.error("Failed to fetch %s: %s", current_url, error)
            break

        product_cards = soup.select("article.product_pod")

        for card in product_cards:

            if len(products) >= limit:
                break

            link = card.select_one("h3 a")

            if not link:
                logger.warning("Skipping product card without link.")
                continue

            product_url = urljoin(
                current_url,
                link.get("href")
            )

            name = link.get("title", link.get_text(strip=True))

            price = card.select_one(".price_color")

            # Visit product details page
            try:
                details = get_soup(product_url, session=session)

                description_element = details.select_one(
                    "#product_description + p"
                )

                description = (
                    description_element.get_text(strip=True)
                    if description_element else None
                )

                breadcrumb = details.select(
                    "ul.breadcrumb li a"
                )

                category = (
                    breadcrumb[-1].get_text(strip=True)
                    if breadcrumb else None
                )

            except requests.RequestException as error:
                logger.warning(
                    "Failed to fetch details for '%s' (%s): %s",
                    name, product_url, error
                )
                description = None
                category = None

            products.append({
                "name": name,
                "price": price.get_text(strip=True) if price else None,
                "url": product_url,
                "description": description,
                "category": category,
                "rating": get_rating(card)
            })

            logger.info("Scraped product %d/%d: %s", len(products), limit, name)
            time.sleep(0.3)

        next_button = soup.select_one("li.next a")

        current_url = (
            urljoin(current_url, next_button["href"])
            if next_button else None
        )

        time.sleep(0.5)

    # Remove duplicates using product URL
    df = pd.DataFrame(products)
    if not df.empty:
        df = df.drop_duplicates(subset=["url"])

    return df


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    os.makedirs("data", exist_ok=True)
    df = scrape_products(limit=20)

    df.to_csv(
        "data/raw_products.csv",
        index=False,
        encoding="utf-8-sig"
    )

    logger.info("Scraped %d products successfully!", len(df))

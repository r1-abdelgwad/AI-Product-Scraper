
import os
import requests
import pandas as pd
import time

from bs4 import BeautifulSoup
from urllib.parse import urljoin


BASE_URL = "https://books.toscrape.com/"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; ProductResearchBot/1.0)"
}


def get_soup(url):
    response = requests.get(
        url,
        headers=HEADERS,
        timeout=15
    )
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

    while current_url and len(products) < limit:

        try:
            soup = get_soup(current_url)
        except requests.RequestException as error:
            print(f"Failed to fetch {current_url}: {error}")
            break

        product_cards = soup.select("article.product_pod")

        for card in product_cards:

            if len(products) >= limit:
                break

            link = card.select_one("h3 a")

            if not link:
                continue

            product_url = urljoin(
                current_url,
                link.get("href")
            )

            name = link.get("title", link.get_text(strip=True))

            price = card.select_one(".price_color")

            # Visit product details page
            try:
                details = get_soup(product_url)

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

            except requests.RequestException:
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
    os.makedirs("data", exist_ok=True)
    df = scrape_products(limit=20)

    df.to_csv(
        "data/raw_products.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print(f"Scraped {len(df)} products successfully!")

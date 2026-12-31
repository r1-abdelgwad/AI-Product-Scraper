
import json
import logging
import os
import time

from groq import Groq
from dotenv import load_dotenv


load_dotenv()

logger = logging.getLogger(__name__)

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("GROQ_API_KEY is missing. Please set it in your .env file.")

client = Groq(api_key=api_key)


def process_product(product, max_retries=3, backoff_factor=1.0):

    prompt = f"""
    You are a product data analysis assistant.

    Analyze the following product information.

    Product name: {product.get('name')}
    Description: {product.get('description')}
    Original category: {product.get('category')}

    Your tasks:
    1. Generate a short and accurate product summary.
    2. Assign one simple product category.
    3. Generate 3 to 5 relevant keywords.

    Use only the provided information.
    Do not invent specifications or features.

    Return valid JSON with these exact fields:
    {{
        "summary": "short summary",
        "ai_category": "product category",
        "keywords": ["keyword1", "keyword2", "keyword3"]
    }}
    """

    product_name = product.get("name")

    for attempt in range(1, max_retries + 1):
        try:
            response = client.chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
            )
            result = json.loads(response.choices[0].message.content)

            logger.info("AI processed product: %s", product_name)
            return {
                "summary": result.get("summary"),
                "ai_category": result.get("ai_category"),
                "keywords": result.get("keywords", [])
            }

        except Exception as error:
            if attempt < max_retries:
                wait_time = backoff_factor * (2 ** (attempt - 1))
                logger.warning(
                    "AI processing attempt %d/%d failed for '%s': %s. Retrying in %.1fs...",
                    attempt, max_retries, product_name, error, wait_time
                )
                time.sleep(wait_time)
            else:
                logger.error(
                    "AI processing failed for '%s' after %d attempts: %s",
                    product_name, max_retries, error
                )

    return {
        "summary": None,
        "ai_category": None,
        "keywords": []
    }

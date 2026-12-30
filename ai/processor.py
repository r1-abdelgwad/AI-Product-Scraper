
import os
import json

from groq import Groq
from dotenv import load_dotenv


load_dotenv()

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("GROQ_API_KEY is missing. Please set it in your .env file.")

client = Groq(api_key=api_key)


def process_product(product):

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

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
        )
        result = json.loads(response.choices[0].message.content)

        return {
            "summary": result.get("summary"),
            "ai_category": result.get("ai_category"),
            "keywords": result.get("keywords", [])
        }

    except Exception as error:

        print(
            f"AI processing failed for "
            f"{product.get('name')}: {error}"
        )

        return {
            "summary": None,
            "ai_category": None,
            "keywords": []
        }

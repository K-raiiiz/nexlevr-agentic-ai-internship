import json
from pathlib import Path

DATA_PATH = Path(__file__).parent / "products.json"


def get_product_price(product_name: str) -> dict:
    """Look up a product's price and stock status from local products.json."""
    query = product_name.strip().lower()
    products = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    for item in products:
        if query in item["name"].lower():
            return {
                "found": True,
                "name": item["name"],
                "price_inr": item["price_inr"],
                "in_stock": item["in_stock"],
            }

    return {"found": False, "query": product_name, "error": "Product not found"}


if __name__ == "__main__":
    print(get_product_price("mouse"))
    print(get_product_price("usb-c hub"))
    print(get_product_price("webcam"))
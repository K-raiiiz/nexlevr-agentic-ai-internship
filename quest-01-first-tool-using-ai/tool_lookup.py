import json
from pathlib import Path

DATA_PATH = Path(__file__).parent / "products.json"


def get_product_price(product_name: str) -> dict:
    """Look up a product's price and stock status from local products.json."""
    if not isinstance(product_name, str) or not product_name.strip():
        return {"found": False, "query": product_name, "error": "Empty product name"}

    query = product_name.strip().lower()

    try:
        raw_text = DATA_PATH.read_text(encoding="utf-8")
        products = json.loads(raw_text)
    except (OSError, json.JSONDecodeError) as exc:
        return {"found": False, "query": product_name, "error": f"Catalog read error: {exc}"}

    if not isinstance(products, list):
        return {"found": False, "query": product_name, "error": "Invalid catalog format"}

    for item in products:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", ""))
        if query in name.lower():
            return {
                "found": True,
                "name": name,
                "price_inr": item.get("price_inr"),
                "in_stock": bool(item.get("in_stock", False)),
            }

    return {"found": False, "query": product_name, "error": "Product not found"}


if __name__ == "__main__":
    print(get_product_price("mouse"))
    print(get_product_price("usb-c hub"))
    print(get_product_price("webcam"))
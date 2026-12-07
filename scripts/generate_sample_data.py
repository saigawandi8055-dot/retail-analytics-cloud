"""Generate a realistic sample retail dataset (CSV) for testing and demo."""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)

CATEGORIES = {
    "Technology": [("Phones", "Smartphone Pro", 699.0), ("Laptops", "Ultrabook 14", 1199.0), ("Accessories", "Wireless Mouse", 39.0)],
    "Furniture": [("Chairs", "Ergonomic Chair", 349.0), ("Tables", "Standing Desk", 549.0), ("Bookcases", "Oak Shelf", 189.0)],
    "Office Supplies": [("Paper", "Premium Paper Pack", 24.0), ("Binders", "Heavy Binder Set", 18.0), ("Storage", "Desk Organizer", 32.0)],
}

REGIONS = {
    "West": [("California", "San Francisco"), ("California", "Los Angeles"), ("Washington", "Seattle")],
    "East": [("New York", "New York"), ("Massachusetts", "Boston"), ("Pennsylvania", "Philadelphia")],
    "Central": [("Illinois", "Chicago"), ("Texas", "Austin"), ("Texas", "Dallas")],
    "South": [("Florida", "Miami"), ("Georgia", "Atlanta"), ("North Carolina", "Charlotte")],
}

SEGMENTS = ["Consumer", "Corporate", "Home Office"]


def generate(output_path: str, num_orders: int = 360) -> None:
    start = datetime(2025, 1, 1)
    customers = [(f"CUST-{i:03d}", f"Customer {i}") for i in range(1, 55)]

    rows = []
    for idx in range(1, num_orders + 1):
        order_date = start + timedelta(days=random.randint(0, 360))
        ship_date = order_date + timedelta(days=random.randint(1, 5))
        cust_id, cust_name = random.choice(customers)
        cat = random.choice(list(CATEGORIES.keys()))
        sub_cat, prod_name, base_price = random.choice(CATEGORIES[cat])
        reg = random.choice(list(REGIONS.keys()))
        state, city = random.choice(REGIONS[reg])
        qty = random.randint(1, 6)
        discount = random.choice([0.0, 0.0, 0.05, 0.1, 0.15, 0.2])
        sales = round(base_price * qty * (1 - discount), 2)
        margin = random.uniform(0.12, 0.35) - discount * 0.4
        profit = round(sales * margin, 2)

        rows.append({
            "Order ID": f"ORD-{2025000 + idx}",
            "Order Date": order_date.strftime("%Y-%m-%d"),
            "Ship Date": ship_date.strftime("%Y-%m-%d"),
            "Customer ID": cust_id,
            "Customer Name": cust_name,
            "Segment": random.choice(SEGMENTS),
            "Region": reg,
            "State": state,
            "City": city,
            "Product ID": f"PRD-{abs(hash(prod_name)) % 10000:04d}",
            "Product Name": prod_name,
            "Category": cat,
            "Sub-Category": sub_cat,
            "Sales": sales,
            "Quantity": qty,
            "Discount": discount,
            "Profit": profit,
        })

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    generate("scripts/sample_retail_sales.csv", 360)
    print("Generated scripts/sample_retail_sales.csv")

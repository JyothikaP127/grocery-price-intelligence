"""Curated seed dataset for the Grocery Price Intelligence Platform.

Everything here is synthetic/illustrative — not scraped, not a claim about
any real retailer's actual prices. See docs/ARCHITECTURE.md §0 (Data policy)
and docs/DATABASE.md.
"""

CATEGORIES = [
    "Grains",
    "Pulses",
    "Flour",
    "Oils",
    "Spices",
    "Dairy",
    "Eggs",
    "Beverages",
    "Snacks",
    "Fruits",
    "Vegetables",
    "Household",
]

# (name, city, state) — curated Bengaluru localities.
AREAS = [
    ("Malleswaram", "Bengaluru", "Karnataka"),
    ("Rajajinagar", "Bengaluru", "Karnataka"),
    ("Indiranagar", "Bengaluru", "Karnataka"),
    ("Jayanagar", "Bengaluru", "Karnataka"),
    ("Koramangala", "Bengaluru", "Karnataka"),
    ("Basavanagudi", "Bengaluru", "Karnataka"),
    ("HSR Layout", "Bengaluru", "Karnataka"),
    ("Whitefield", "Bengaluru", "Karnataka"),
    ("Yeshwanthpur", "Bengaluru", "Karnataka"),
    ("Hebbal", "Bengaluru", "Karnataka"),
    ("Marathahalli", "Bengaluru", "Karnataka"),
    ("Vijayanagar", "Bengaluru", "Karnataka"),
    ("Banashankari", "Bengaluru", "Karnataka"),
    ("Electronic City", "Bengaluru", "Karnataka"),
]

# (name, source_type, website_url, description). No invented URLs — kept
# None since these are demo sources, not real integrations.
PRICE_SOURCES = [
    (
        "GreenCart Grocers (Demo)",
        "online_retailer",
        None,
        "Demo online retailer source — illustrative seed data only, not a real company.",
    ),
    (
        "CityMart Supermarket (Demo)",
        "supermarket_chain",
        None,
        "Demo supermarket chain source — illustrative seed data only, not a real company.",
    ),
    (
        "QuickBasket Platform (Demo)",
        "grocery_platform",
        None,
        "Demo grocery delivery platform source — illustrative seed data only, not a real company.",
    ),
    (
        "ValueGrocer Curated (Demo)",
        "manual_curated",
        None,
        "Manually curated demo source covering everyday staples.",
    ),
    (
        "FreshDaily Retail (Demo)",
        "online_retailer",
        None,
        "Demo source focused on fresh/daily items — illustrative seed data only.",
    ),
    (
        "DailyNeeds Express (Demo)",
        "grocery_platform",
        None,
        "Demo quick-commerce style source for everyday small baskets.",
    ),
]

# Which categories each source is modeled as covering — not every source
# carries every category, so comparisons realistically have gaps.
SOURCE_CATEGORY_COVERAGE = {
    "GreenCart Grocers (Demo)": set(CATEGORIES),
    "CityMart Supermarket (Demo)": set(CATEGORIES),
    "QuickBasket Platform (Demo)": set(CATEGORIES) - {"Household"},
    "ValueGrocer Curated (Demo)": {"Grains", "Pulses", "Flour", "Oils", "Spices", "Household"},
    "FreshDaily Retail (Demo)": {"Fruits", "Vegetables", "Dairy", "Eggs", "Beverages", "Snacks"},
    "DailyNeeds Express (Demo)": {"Dairy", "Eggs", "Beverages", "Snacks", "Household", "Spices"},
}

# Rough relative pricing posture per source, applied as a multiplier on the
# illustrative base price. >1 = pricier (convenience/delivery), <1 = cheaper.
SOURCE_PRICE_MULTIPLIER = {
    "GreenCart Grocers (Demo)": 1.04,
    "CityMart Supermarket (Demo)": 1.00,
    "QuickBasket Platform (Demo)": 1.03,
    "ValueGrocer Curated (Demo)": 0.96,
    "FreshDaily Retail (Demo)": 1.08,
    "DailyNeeds Express (Demo)": 1.10,
}

# (name, brand, quantity, unit, base_price_inr)
# base_price_inr is an illustrative synthetic figure for the demo dataset —
# not sourced from, or a claim about, any real retailer's actual prices.
PRODUCT_CATALOG: dict[str, list[tuple[str, str, float, str, float]]] = {
    "Grains": [
        ("Sona Masoori Rice", "India Gate", 1, "kg", 60),
        ("Sona Masoori Rice", "India Gate", 5, "kg", 280),
        ("Sona Masoori Rice", "India Gate", 10, "kg", 540),
        ("Basmati Rice", "Kohinoor", 1, "kg", 120),
        ("Wheat (Whole)", "Local", 1, "kg", 45),
        ("Poha (Flattened Rice)", "Local", 500, "g", 40),
        ("Rava (Semolina)", "Local", 500, "g", 35),
    ],
    "Pulses": [
        ("Toor Dal", "Tata Sampann", 500, "g", 65),
        ("Toor Dal", "Tata Sampann", 1, "kg", 125),
        ("Moong Dal", "Tata Sampann", 500, "g", 70),
        ("Moong Dal", "Tata Sampann", 1, "kg", 135),
        ("Chana Dal", "Local", 500, "g", 60),
        ("Urad Dal", "Local", 500, "g", 68),
        ("Masoor Dal", "Local", 500, "g", 58),
        ("Rajma (Kidney Beans)", "Local", 500, "g", 75),
        ("Chickpeas (Kabuli Chana)", "Local", 500, "g", 62),
    ],
    "Flour": [
        ("Wheat Atta", "Aashirvaad", 1, "kg", 48),
        ("Wheat Atta", "Aashirvaad", 5, "kg", 230),
        ("Wheat Atta", "Aashirvaad", 10, "kg", 440),
        ("Maida (All-Purpose Flour)", "Local", 1, "kg", 42),
        ("Besan (Gram Flour)", "Local", 500, "g", 55),
        ("Rice Flour", "Local", 500, "g", 38),
    ],
    "Oils": [
        ("Sunflower Oil", "Fortune", 1, "litre", 145),
        ("Sunflower Oil", "Fortune", 5, "litre", 680),
        ("Groundnut Oil", "Local", 1, "litre", 185),
        ("Mustard Oil", "Fortune", 1, "litre", 160),
        ("Olive Oil", "Local", 500, "ml", 420),
        ("Ghee", "Amul", 500, "ml", 320),
        ("Ghee", "Amul", 1, "litre", 600),
    ],
    "Spices": [
        ("Turmeric Powder", "Everest", 100, "g", 35),
        ("Red Chilli Powder", "Everest", 100, "g", 40),
        ("Coriander Powder", "Everest", 100, "g", 32),
        ("Garam Masala", "MDH", 100, "g", 90),
        ("Cumin Seeds", "Local", 100, "g", 55),
        ("Mustard Seeds", "Local", 100, "g", 25),
        ("Salt (Iodized)", "Tata", 1, "kg", 22),
        ("Black Pepper", "Local", 50, "g", 85),
    ],
    "Dairy": [
        ("Full Cream Milk", "Nandini", 500, "ml", 32),
        ("Full Cream Milk", "Nandini", 1, "litre", 62),
        ("Toned Milk", "Nandini", 500, "ml", 26),
        ("Toned Milk", "Nandini", 1, "litre", 50),
        ("Curd", "Nandini", 400, "g", 35),
        ("Curd", "Nandini", 1, "kg", 78),
        ("Paneer", "Local", 200, "g", 90),
        ("Butter", "Amul", 100, "g", 58),
        ("Cheese Slices", "Amul", 200, "g", 120),
    ],
    "Eggs": [
        ("Eggs (White)", "Local", 6, "piece", 42),
        ("Eggs (White)", "Local", 12, "piece", 78),
        ("Eggs (Brown)", "Local", 6, "piece", 48),
    ],
    "Beverages": [
        ("Tea Powder", "Tata Tea", 250, "g", 130),
        ("Tea Powder", "Tata Tea", 500, "g", 250),
        ("Instant Coffee", "Nescafe", 50, "g", 160),
        ("Filter Coffee Powder", "Local", 200, "g", 140),
        ("Packaged Drinking Water", "Bisleri", 1, "litre", 20),
        ("Fruit Juice (Mixed Fruit)", "Local", 1, "litre", 110),
    ],
    "Snacks": [
        ("Potato Chips", "Local", 100, "g", 20),
        ("Biscuits (Glucose)", "Parle", 100, "g", 10),
        ("Biscuits (Glucose)", "Parle", 250, "g", 25),
        ("Namkeen Mixture", "Local", 200, "g", 60),
        ("Chocolate Bar", "Local", 50, "g", 40),
    ],
    "Fruits": [
        ("Banana", "Local", 1, "kg", 45),
        ("Apple", "Local", 1, "kg", 180),
        ("Pomegranate", "Local", 1, "kg", 150),
        ("Orange", "Local", 1, "kg", 90),
        ("Grapes", "Local", 500, "g", 70),
    ],
    "Vegetables": [
        ("Onion", "Local", 1, "kg", 35),
        ("Onion", "Local", 5, "kg", 160),
        ("Potato", "Local", 1, "kg", 30),
        ("Potato", "Local", 5, "kg", 140),
        ("Tomato", "Local", 1, "kg", 40),
        ("Carrot", "Local", 500, "g", 30),
        ("Cabbage", "Local", 1, "kg", 25),
        ("Cauliflower", "Local", 1, "kg", 35),
        ("Spinach", "Local", 250, "g", 20),
        ("Capsicum", "Local", 500, "g", 45),
    ],
    "Household": [
        ("Dishwashing Liquid", "Vim", 500, "ml", 85),
        ("Laundry Detergent Powder", "Surf Excel", 1, "kg", 140),
        ("Laundry Detergent Powder", "Surf Excel", 2, "kg", 260),
        ("Toilet Cleaner", "Harpic", 500, "ml", 95),
        ("Floor Cleaner", "Lizol", 500, "ml", 110),
        ("Garbage Bags", "Local", 1, "pack", 90),
        ("Tissue Paper Roll", "Local", 1, "pack", 70),
    ],
}


def normalize(quantity: float, unit: str) -> tuple[float | None, str | None]:
    """Convert to a base weight/volume unit (grams or ml) for price-per-kg /
    price-per-litre comparisons. Returns (None, None) when not applicable
    (e.g. 'piece', 'pack')."""
    unit = unit.lower()
    if unit == "kg":
        return quantity * 1000, "g"
    if unit == "g":
        return quantity, "g"
    if unit == "litre":
        return quantity * 1000, "ml"
    if unit == "ml":
        return quantity, "ml"
    return None, None

# Store limits, default grocery items, and helper to copy item lists

# Find the main project folder so history.txt works regardless of where Python is run from
norm_path = __file__.replace("\\", "/")
path_parts = norm_path.split("/")
if len(path_parts) > 2:
    PROJECT_DIR = "/".join(path_parts[:-2])
    if PROJECT_DIR == "":
        PROJECT_DIR = "/"
else:
    PROJECT_DIR = "."

HISTORY_FILE = PROJECT_DIR + "/history.txt"

# Store parameters for each delivery cycle
TRUCK_CAPACITY = 200      # max total units the delivery truck can carry
BUDGET = 1000.0           # max rupees available to spend in one cycle
CYCLE_DAYS = 7            # fixed 7 days between supplier deliveries
ALPHA = 0.50              # 1.0 = customer demand priority, 0.0 = profit priority
MOVING_AVG_WINDOW = 3     # number of past cycles used for average sales

# Default 10 store products
ITEMS = [
    {"name": "Whole Milk (1L)",       "sales_per_day": 14.0, "asks_per_day": 0.0, "cost": 2.20, "profit": 0.90, "current_stock": 18, "min_stock": 35, "shelf_life": 6,   "recent_sales": [13.0, 14.0, 15.0]},
    {"name": "Organic Bananas",       "sales_per_day": 18.0, "asks_per_day": 0.0, "cost": 1.50, "profit": 0.70, "current_stock": 25, "min_stock": 40, "shelf_life": 4,   "recent_sales": [17.0, 18.0, 19.0]},
    {"name": "Sourdough Bread",       "sales_per_day": 9.0,  "asks_per_day": 1.0, "cost": 3.00, "profit": 1.60, "current_stock": 10, "min_stock": 20, "shelf_life": 3,   "recent_sales": [8.5, 9.0, 9.5]},
    {"name": "Free-Range Eggs (12)",  "sales_per_day": 11.0, "asks_per_day": 0.0, "cost": 3.50, "profit": 1.40, "current_stock": 14, "min_stock": 28, "shelf_life": 14,  "recent_sales": [10.0, 11.0, 12.0]},
    {"name": "Greek Yogurt",          "sales_per_day": 8.0,  "asks_per_day": 1.0, "cost": 2.80, "profit": 1.50, "current_stock": 12, "min_stock": 18, "shelf_life": 10,  "recent_sales": [7.5, 8.0, 8.5]},
    {"name": "Olive Oil (500ml)",     "sales_per_day": 3.0,  "asks_per_day": 0.0, "cost": 8.00, "profit": 5.20, "current_stock": 4,  "min_stock": 0,  "shelf_life": 180, "recent_sales": [3.0, 3.0, 3.0]},
    {"name": "Coffee Beans (250g)",   "sales_per_day": 5.0,  "asks_per_day": 0.0, "cost": 7.50, "profit": 4.80, "current_stock": 6,  "min_stock": 0,  "shelf_life": 90,  "recent_sales": [4.5, 5.0, 5.5]},
    {"name": "Cheddar Cheese",        "sales_per_day": 6.0,  "asks_per_day": 0.0, "cost": 4.50, "profit": 2.60, "current_stock": 8,  "min_stock": 0,  "shelf_life": 21,  "recent_sales": [5.5, 6.0, 6.5]},
    {"name": "Fresh Spinach",         "sales_per_day": 10.0, "asks_per_day": 2.0, "cost": 1.80, "profit": 0.85, "current_stock": 15, "min_stock": 25, "shelf_life": 3,   "recent_sales": [9.5, 10.0, 10.5]},
    {"name": "Orange Juice (1L)",     "sales_per_day": 7.0,  "asks_per_day": 0.0, "cost": 3.20, "profit": 1.75, "current_stock": 9,  "min_stock": 0,  "shelf_life": 7,   "recent_sales": [6.5, 7.0, 7.5]},
]


def copy_items(source_items):
    # Copy each dict and its recent_sales list so edits don't modify ITEMS
    copied = []
    for item in source_items:
        item_copy = item.copy()
        if "recent_sales" in item and item["recent_sales"]:
            item_copy["recent_sales"] = item["recent_sales"].copy()
        else:
            item_copy["recent_sales"] = [float(item["sales_per_day"])]
        copied.append(item_copy)
    return copied
# Read, append, and reset past cycle records in history.txt

import os

from inventory_data.store_config import HISTORY_FILE, PROJECT_DIR

# Default 6 past cycles used when resetting store data
INITIAL_HISTORY_TEXT = """cycle,alpha,truck_used,truck_cap,budget_used,budget_cap,total_sales,total_profit,top_items
Cycle 1,0.50,185,200,940.00,1000.00,820,412.50,Whole Milk; Bananas; Eggs
Cycle 2,0.30,192,200,985.50,1000.00,760,468.00,Olive Oil; Coffee Beans; Cheddar Cheese
Cycle 3,0.70,200,200,890.00,1000.00,910,375.20,Whole Milk; Bananas; Sourdough Bread
Cycle 4,0.50,196,200,962.00,1000.00,855,436.80,Whole Milk; Eggs; Greek Yogurt
Cycle 5,0.40,200,200,992.50,1000.00,830,455.40,Coffee Beans; Cheddar Cheese; Whole Milk
Cycle 6,0.60,198,200,954.00,1000.00,895,428.90,Bananas; Whole Milk; Orange Juice
"""


def reset_history_file():
    # Restore history.txt back to the initial 6 rows
    f = open(HISTORY_FILE, mode="w", encoding="utf-8")
    f.write(INITIAL_HISTORY_TEXT)
    f.close()


def load_history():
    # Return empty list if history.txt hasn't been created yet
    if "history.txt" not in os.listdir(PROJECT_DIR):
        return []

    f = open(HISTORY_FILE, mode="r", encoding="utf-8")
    raw_lines = f.readlines()
    f.close()

    # Ignore blank lines at the end of the file
    lines = []
    for line in raw_lines:
        clean = line.strip()
        if clean:
            lines.append(clean)

    if len(lines) <= 1:
        return []

    headers = lines[0].split(",")
    rows = []
    for line in lines[1:]:
        values = line.split(",")
        row = {}
        for idx in range(len(headers)):
            if idx < len(values):
                row[headers[idx]] = values[idx]
            else:
                row[headers[idx]] = ""
        rows.append(row)
    return rows


def append_history(entry):
    # Check existing file first so we only write a header when empty
    fieldnames = [
        "cycle", "alpha", "truck_used", "truck_cap",
        "budget_used", "budget_cap", "total_sales", "total_profit", "top_items",
    ]
    existing_text = ""
    if "history.txt" in os.listdir(PROJECT_DIR):
        f_read = open(HISTORY_FILE, mode="r", encoding="utf-8")
        existing_text = f_read.read()
        f_read.close()

    needs_header = len(existing_text.strip()) == 0
    needs_leading_newline = (not needs_header) and (not existing_text.endswith("\n"))

    f = open(HISTORY_FILE, mode="a", encoding="utf-8")
    if needs_header:
        f.write(",".join(fieldnames) + "\n")
    elif needs_leading_newline:
        f.write("\n")

    # Clean commas/newlines so each field stays in its own column
    row_values = []
    for col in fieldnames:
        clean_val = str(entry[col]).replace(",", " ").replace("\n", " ")
        row_values.append(clean_val)
    f.write(",".join(row_values) + "\n")
    f.close()
# Terminal CLI output and normal + edge-case demo scenarios

from cycle_simulator.cycle_updater import STATE
from inventory_data.history_store import load_history
from inventory_data.store_config import ALPHA, BUDGET, CYCLE_DAYS, ITEMS, TRUCK_CAPACITY
from restock_allocator.greedy_allocator import calculate_restock


def print_plan(title, items, truck_capacity, budget, cycle_days, alpha):
    print(f"\n=== {title} ===")
    result = calculate_restock(items, truck_capacity, budget, cycle_days, alpha)
    if not result["plan"]:
        print("No items restocked (empty list or zero capacity/budget).")
    for r in result["plan"]:
        print(
            f"{r['name']:22s} | Score={r['score']:.3f} | EffDays={r['effective_days']}d | "
            f"Need={r['needed']:3d} | Min={r['min_restock_qty']:2d} + Cyc={r['extra_restock_qty']:3d} + Buf={r['buffer_restock_qty']:3d} = {r['restock_qty']:3d} | "
            f"{r['status']}"
        )
    s = result["summary"]
    print(
        f"Summary: {s['truck_used']}/{s['truck_capacity']} units | "
        f"₹{s['budget_used']}/₹{s['budget_capacity']} budget | "
        f"Expected Profit: ₹{s['expected_profit']}"
    )


def run_cli():
    print("=== GreenCart Past Cycle History (from history.txt) ===")
    for row in load_history():
        print(
            f"{row['cycle']} | alpha={row['alpha']} | "
            f"Space={row['truck_used']}/{row['truck_cap']} | "
            f"Budget=₹{row['budget_used']}/₹{row['budget_cap']} | "
            f"Sales={row['total_sales']} | Profit=₹{row['total_profit']}"
        )
    print_plan(f"Restock Plan (alpha={ALPHA}, Space={TRUCK_CAPACITY}, Budget=₹{BUDGET})", STATE["items"], TRUCK_CAPACITY, BUDGET, CYCLE_DAYS, ALPHA)


def run_demos():
    # Normal Case 1: Balanced defaults (truck fills to 200/200)
    print_plan("NORMAL CASE 1: Balanced (alpha=0.50, Truck=200, Budget=₹1000)", ITEMS, 200, 1000.0, 7, 0.50)

    # Normal Case 2: Profit-focused tight budget (alpha=0.00, Truck=200, Budget=₹450)
    print_plan("NORMAL CASE 2: Profit Priority & Tight Budget (alpha=0.00, Truck=200, Budget=₹450)", ITEMS, 200, 450.0, 7, 0.00)

    # Normal Case 3: Surplus capacity triggering Pass 3 buffer (> 21 days shelf life)
    print_plan("NORMAL CASE 3: Surplus Capacity Triggering Pass 3 Buffer (alpha=0.50, Truck=500, Budget=₹5000)", ITEMS, 500, 5000.0, 7, 0.50)

    # Edge Case 1: Zero truck capacity & zero budget
    print_plan("EDGE CASE 1A: Zero Truck Capacity", ITEMS, 0, 1000.0, 7, 0.50)
    print_plan("EDGE CASE 1B: Zero Budget", ITEMS, 200, 0.0, 7, 0.50)

    # Edge Case 2: Empty items list
    print_plan("EDGE CASE 2: Empty Inventory List", [], 200, 1000.0, 7, 0.50)

    # Edge Case 3: 1-day shelf life, over-stocked item, and 0-demand item
    edge_items = [
        {"name": "Fresh Berries",   "sales_per_day": 5.0, "asks_per_day": 0.0, "cost": 3.0, "profit": 1.2, "current_stock": 0,  "min_stock": 15, "shelf_life": 1},
        {"name": "Bottled Water",   "sales_per_day": 4.0, "asks_per_day": 0.0, "cost": 1.0, "profit": 0.5, "current_stock": 40, "min_stock": 10, "shelf_life": 365},
        {"name": "Specialty Spice", "sales_per_day": 0.0, "asks_per_day": 0.0, "cost": 5.0, "profit": 2.0, "current_stock": 0,  "min_stock": 5,  "shelf_life": 180},
    ]
    print_plan("EDGE CASE 3: 1-Day Shelf Life, Over-Stocked & Zero-Demand", edge_items, 50, 500.0, 7, 0.50)
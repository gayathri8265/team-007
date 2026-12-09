# Live store state, cycle simulation, moving average update, and history logging

import random

from inventory_data.history_store import append_history, load_history, reset_history_file
from inventory_data.store_config import ALPHA, BUDGET, CYCLE_DAYS, ITEMS, MOVING_AVG_WINDOW, TRUCK_CAPACITY, copy_items
from restock_allocator.greedy_allocator import calculate_restock

# Current store inventory stored in memory while running
STATE = {
    "items": copy_items(ITEMS),
}


def reset_state():
    # Reset live items and history.txt back to default starting state
    STATE["items"] = copy_items(ITEMS)
    reset_history_file()
    return {
        "truck_capacity": TRUCK_CAPACITY,
        "budget": BUDGET,
        "cycle_days": CYCLE_DAYS,
        "alpha": ALPHA,
        "items": STATE["items"],
        "history": load_history(),
    }


def approve_restock_cycle(items, truck_capacity, budget, cycle_days, alpha):
    # Compute the plan first so we know how many new units are added
    result = calculate_restock(items, truck_capacity, budget, cycle_days, alpha)
    plan_by_name = {}
    for row in result["plan"]:
        plan_by_name[row["name"]] = row

    total_realized_sales = 0
    total_realized_profit = 0.0
    updated_items = []

    for item in items:
        item_copy = item.copy()
        if "recent_sales" in item_copy and item_copy["recent_sales"]:
            recent = item_copy["recent_sales"].copy()
        else:
            recent = [float(item_copy["sales_per_day"])]
        row = plan_by_name[item_copy["name"]]

        restock_qty = row["restock_qty"]
        available = int(item_copy["current_stock"]) + restock_qty
        eff_days = row["effective_days"]

        # Simulate weekly sales with +/-15% random customer demand variation
        simulated_demand = round(row["demand_per_day"] * eff_days * random.uniform(0.85, 1.15))
        sold_units = min(available, max(0, simulated_demand))

        total_realized_sales += sold_units
        total_realized_profit += sold_units * float(item_copy["profit"])

        # Update 3-cycle moving average for daily sales
        if eff_days > 0:
            cycle_rate = round(sold_units / eff_days, 2)
        else:
            cycle_rate = float(item_copy["sales_per_day"])
        recent.append(cycle_rate)
        recent = recent[-MOVING_AVG_WINDOW:]
        item_copy["recent_sales"] = recent
        item_copy["sales_per_day"] = round(sum(recent) / len(recent), 2)

        # Fulfilled customer requests move into regular sales; keep unstocked requests
        if restock_qty > 0:
            item_copy["asks_per_day"] = 0.0

        # Items with shelf life shorter than the cycle expire before next delivery
        shelf_life = int(item_copy.get("shelf_life", 0))
        if shelf_life > 0 and shelf_life < int(cycle_days):
            item_copy["current_stock"] = 0
        else:
            item_copy["current_stock"] = max(0, available - sold_units)

        updated_items.append(item_copy)

    history = load_history()
    STATE["items"] = updated_items

    summary = result["summary"]
    restocked_names = []
    for row in result["plan"]:
        if row.get("restock_qty", 0) > 0:
            restocked_names.append(row["name"].split(" (")[0])
    top_items = "; ".join(restocked_names)[:60]
    if not top_items:
        top_items = "None"

    entry = {
        "cycle": f"Cycle {len(history) + 1}",
        "alpha": f"{summary['alpha']:.2f}",
        "truck_used": summary["truck_used"],
        "truck_cap": summary["truck_capacity"],
        "budget_used": f"{summary['budget_used']:.2f}",
        "budget_cap": f"{summary['budget_capacity']:.2f}",
        "total_sales": total_realized_sales,
        "total_profit": f"{total_realized_profit:.2f}",
        "top_items": top_items,
    }
    append_history(entry)

    return {
        "approved_entry": entry,
        "history": load_history(),
        "items": updated_items,
        "plan_result": result,
    }
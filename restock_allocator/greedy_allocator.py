# Greedy 3-pass restock allocator and cycle summary

from priority_scoring.item_scorer import score_items
from priority_scoring.score_helpers import get_buffer_key
from restock_allocator.allocation_helpers import determine_status, take_units


def calculate_restock(items, truck_capacity, budget, cycle_days, alpha):
    # Exit safely if there are no items or zero truck/budget capacity
    empty_summary = {
        "truck_used": 0,
        "truck_capacity": int(truck_capacity),
        "budget_used": 0.0,
        "budget_capacity": round(float(budget), 2),
        "expected_profit": 0.0,
        "expected_sales": 0,
        "alpha": round(float(alpha), 2),
        "cycle_days": int(cycle_days),
    }
    if not items or budget <= 0 or truck_capacity <= 0:
        return {"plan": [], "summary": empty_summary}

    scored = score_items(items, budget, cycle_days, alpha)
    remaining_space = int(truck_capacity)
    remaining_budget = float(budget)

    # Pass 1: bring essential items up to their minimum floor first
    for entry in scored:
        qty, remaining_space, remaining_budget = take_units(
            entry["cost"], entry["min_needed"], remaining_space, remaining_budget
        )
        entry["min_restock_qty"] = qty

    # Pass 2: fill remaining current-cycle demand in priority score order
    for entry in scored:
        extra_needed = entry["needed"] - entry["min_restock_qty"]
        qty, remaining_space, remaining_budget = take_units(
            entry["cost"], extra_needed, remaining_space, remaining_budget
        )
        entry["extra_restock_qty"] = qty

    # Pass 3: if space and budget remain, add up to 2 weeks buffer for long-shelf items (> 21 days)
    if remaining_space > 0 and remaining_budget > 0:
        buffer_candidates = sorted(scored, key=get_buffer_key, reverse=True)
        for entry in buffer_candidates:
            if remaining_space <= 0 or remaining_budget <= 0:
                break
            shelf_life = entry["shelf_life"]
            if shelf_life <= 21:
                continue
            max_cover_days = min(int(cycle_days) + 14, shelf_life)
            max_total_needed = max(0, round(max_cover_days * entry["demand_per_day"]) - entry["current_stock"])
            already_qty = entry["min_restock_qty"] + entry["extra_restock_qty"]
            buffer_needed = max(0, max_total_needed - already_qty)
            qty, remaining_space, remaining_budget = take_units(
                entry["cost"], buffer_needed, remaining_space, remaining_budget
            )
            entry["buffer_restock_qty"] = qty

    # Calculate final totals for units, cost, expected profit, and expected sales
    total_units = 0
    total_cost = 0.0
    total_profit = 0.0
    total_expected_sales = 0

    for entry in scored:
        qty = entry["min_restock_qty"] + entry["extra_restock_qty"] + entry["buffer_restock_qty"]
        entry["restock_qty"] = qty
        entry["total_cost"] = round(qty * entry["cost"], 2)
        entry["total_profit"] = round(qty * entry["profit"], 2)
        entry["status"] = determine_status(entry, qty)

        total_units += qty
        total_cost += entry["total_cost"]
        total_profit += entry["total_profit"]
        total_expected_sales += min(
            round(entry["demand_per_day"] * entry["effective_days"]),
            entry["current_stock"] + qty,
        )
# Package final totals so CLI, demos, and web UI read the same dictionary
    summary = {
        "truck_used": total_units,
        "truck_capacity": int(truck_capacity),
        "budget_used": round(total_cost, 2),
        "budget_capacity": round(float(budget), 2),
        "expected_profit": round(total_profit, 2),
        "expected_sales": total_expected_sales,
        "alpha": round(float(alpha), 2),
        "cycle_days": int(cycle_days),
    }
    return {"plan": scored, "summary": summary}
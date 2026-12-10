# Cap helper and status labels for restock allocation


def take_units(cost, target_qty, remaining_space, remaining_budget):
    # Buy up to target_qty units without exceeding truck space or budget
    if target_qty <= 0 or remaining_space <= 0:
        return 0, remaining_space, remaining_budget

    if cost > 0:
        can_afford = int(remaining_budget // cost)
    else:
        can_afford = target_qty

    qty = min(target_qty, remaining_space, can_afford)
    new_space = remaining_space - qty
    # Round to avoid tiny decimal drift (like 2.9999999 instead of 3.00)
    new_budget = round(remaining_budget - qty * cost, 4)
    return qty, new_space, new_budget


def determine_status(entry, qty):
    # Return a clear label showing how much of the item's need was met
    # Check buffer first, then full stock, then partial/min-only caps
    if entry["buffer_restock_qty"] > 0:
        return "Full + Buffer"
    if entry["needed"] == 0:
        return "Stock Sufficient"
    if qty == entry["needed"]:
        return "Full Restock"
    if qty > 0 and entry["extra_restock_qty"] == 0 and entry["min_restock_qty"] > 0:
        return "Min Only (Capped)"
    if qty > 0:
        return "Partial (Capped)"
    return "Skipped (Cap Full)"
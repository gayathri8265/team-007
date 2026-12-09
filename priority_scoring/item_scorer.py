# Score items using daily demand, profit efficiency, and shelf life

from priority_scoring.score_helpers import get_priority_key, normalize


def score_items(items, budget, cycle_days, alpha):
    raw_profit = []
    raw_customer = []

    # Collect daily demand and profit efficiency for each item first
    for item in items:
        cost = float(item["cost"])
        profit = float(item["profit"])
        sales = float(item["sales_per_day"])
        asks = float(item.get("asks_per_day", 0.0))

        # Combine regular sales and customer requests into total daily demand
        demand = sales + asks

        if budget > 0:
            b_pct = (cost / budget) * 100.0
        else:
            b_pct = 0.0

        # Profit efficiency measures profit earned per 1% of budget spent
        if b_pct > 0:
            p_score = profit / b_pct
        else:
            p_score = 0.0

        raw_profit.append(p_score)
        raw_customer.append(demand)

    # Normalize both lists into [0, 1] before mixing with alpha
    norm_profit = normalize(raw_profit)
    norm_customer = normalize(raw_customer)

    scored = []
    for idx in range(len(items)):
        item = items[idx]
        score = alpha * norm_customer[idx] + (1.0 - alpha) * norm_profit[idx]

        current_stock = int(item["current_stock"])
        sales = float(item["sales_per_day"])
        asks = float(item.get("asks_per_day", 0.0))
        demand = sales + asks
        shelf_life = int(item.get("shelf_life", 0))

        # Cap cover days by shelf life so perishable stock doesn't spoil
        if shelf_life > 0:
            effective_days = min(int(cycle_days), shelf_life)
        else:
            effective_days = int(cycle_days)

        needed = max(0, round(effective_days * demand) - current_stock)
        min_stock = int(item.get("min_stock", 0))

        # Keep minimum floor <= needed so short-shelf items aren't over-ordered
        min_needed = min(needed, max(0, min_stock - current_stock))

        scored.append({
            "name": item["name"],
            "sales_per_day": round(sales, 2),
            "asks_per_day": round(asks, 2),
            "demand_per_day": round(demand, 2),
            "cost": float(item["cost"]),
            "profit": float(item["profit"]),
            "current_stock": current_stock,
            "min_stock": min_stock,
            "shelf_life": shelf_life,
            "effective_days": effective_days,
            "min_needed": min_needed,
            "score": round(score, 4),
            "needed": needed,
            "min_restock_qty": 0,
            "extra_restock_qty": 0,
            "buffer_restock_qty": 0,
        })

    # Sort items from highest priority score to lowest
    return sorted(scored, key=get_priority_key, reverse=True)
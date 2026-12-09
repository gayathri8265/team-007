# Helper functions for min-max scaling and sorting order


def normalize(values):
    # Scale numbers to [0.0, 1.0] so demand and profit can be compared fairly
    if not values:
        return []
    lo = min(values)
    hi = max(values)
    result = []

    # Avoid dividing by 0 if all items have the exact same value
    if hi == lo:
        for _ in values:
            result.append(1.0)
        return result

    for v in values:
        result.append((v - lo) / (hi - lo))
    return result


def get_priority_key(entry):
    # Higher priority score goes first; higher daily demand breaks ties
    return (entry["score"], entry["demand_per_day"])


def get_buffer_key(entry):
    # Extra buffer stock prefers items with longer shelf life first
    return (entry["shelf_life"], entry["score"])
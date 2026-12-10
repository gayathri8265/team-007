# GreenCart — Store Restocking System (Team 007)

**Quick commands** (run inside `team-007/`):
- `python restock.py` — Launch the local web UI at `http://127.0.0.1:8000`
- `python restock.py --cli` — Print past cycle history and the default restock plan in the terminal
- `python restock.py --demo` — Run all Normal Case and Edge Case demos in the terminal

---

## 1. Problem Statement & What We Built

**Problem:** GreenCart is a neighborhood grocery store where every product sells at a different daily pace, has a different cost, profit margin, and shelf life, and restock deliveries arrive only on a fixed schedule (no emergency mid-cycle deliveries). Every delivery cycle is limited by both **truck space** and **budget**, so the store cannot restock unlimited quantities.

**What we built:** We designed a **priority-based inventory restocking system** that decides *which* items to restock and *how many* units to order in each delivery cycle by balancing **customer satisfaction** (daily sales + unmet customer requests) and **profit efficiency** (profit earned per percentage of budget spent), controlled by a tunable weight `α` in `[0, 1]`:
- `α = 1.0`: Maximum customer satisfaction (prioritize highest daily demand)
- `α = 0.0`: Maximum profit efficiency (prioritize highest profit per rupee spent)
- `α = 0.5`: Balanced priority (default)

---

## 2. Project Folder Structure (5 Equal Parts)

1. `inventory_data/` ([store_config.py](inventory_data/store_config.py), [history_store.py](inventory_data/history_store.py)) — Stores parameters (`TRUCK_CAPACITY`, `BUDGET`, `CYCLE_DAYS`, `ALPHA`, `MOVING_AVG_WINDOW`), the 10-item `ITEMS` dataset, `copy_items()`, and `history.txt` helpers (`load_history()`, `append_history()`, `reset_history_file()`).
2. `priority_scoring/` ([score_helpers.py](priority_scoring/score_helpers.py), [item_scorer.py](priority_scoring/item_scorer.py)) — Implements min-max `normalize()`, named sorting keys (`get_priority_key()`, `get_buffer_key()`), and `score_items()` to compute demand, profit efficiency, shelf-life-bounded cycle need, and combined priority scores.
3. `restock_allocator/` ([allocation_helpers.py](restock_allocator/allocation_helpers.py), [greedy_allocator.py](restock_allocator/greedy_allocator.py)) — Implements `take_units()`, `determine_status()`, and `calculate_restock()` for the 3-pass greedy allocation (Pass 1: Min Floor, Pass 2: Cycle Demand, Pass 3: Buffer) and plan summary.
4. `cycle_simulator/` ([cycle_updater.py](cycle_simulator/cycle_updater.py), [cli_and_demos.py](cycle_simulator/cli_and_demos.py)) — Manages live `STATE`, `reset_state()`, `approve_restock_cycle()` (±15% demand simulation, 3-cycle moving average, expiry), `run_cli()`, and `run_demos()`.
5. `web_interface/` ([routes.py](web_interface/routes.py), [server.py](web_interface/server.py), [interface.html](web_interface/interface.html)) — Optional local web server and interactive UI with live sliders, editable inventory table, history table, and charts.
6. Root launchers: [restock.py](restock.py) and [main.py](main.py) — Entry scripts routing to `--cli`, `--demo`, or the web UI.

---

## 3. Assumptions (Directly From Final Code)

Every assumption below corresponds directly to the logic implemented in the Python modules:

1. **1 unit = 1 truck space unit (`take_units`)**: Truck space decreases by `qty` (number of units), regardless of weight or physical box dimensions, keeping truck capacity a single integer count.
2. **Fixed delivery interval with no emergency restocks (`CYCLE_DAYS = 7`)**: Deliveries only occur once every 7 days; mid-week stockouts wait until the next cycle.
3. **Cannot stock more days than shelf life (`effective_days = min(cycle_days, shelf_life)`)**: Perishable items are capped at what can sell before expiring so the store does not deliberately order goods that will spoil.
4. **Minimum safety floor never forces spoilage (`min_needed = min(needed, max(0, min_stock - current_stock))`)**: Essential staples have a `min_stock` floor rescued first in Pass 1, but `min_needed` is bounded above by `needed` so a short-shelf item is never forced above what can sell in `effective_days`.
5. **Customer requests add directly to daily demand (`demand = sales_per_day + asks_per_day`)**: Unfulfilled customer asks (`asks_per_day`) count alongside regular sales (`sales_per_day`). Once restocked (`restock_qty > 0`), those requests become part of regular sales and `asks_per_day` resets to `0.0`.
6. **Min-max normalization makes demand and profit comparable (`normalize`)**: Daily units sold and profit per % of budget have completely different units, so both are scaled to `[0.0, 1.0]` before combining with `alpha`. If all items have identical values (`hi == lo`), all receive `1.0` to avoid division by zero.
7. **Whole-unit purchases only (`int(remaining_budget // cost)`)**: Partial/fractional items cannot be bought, and `remaining_budget` is rounded to 4 decimal places (`round(..., 4)`) to prevent floating-point drift from dropping an affordable unit.
8. **Extra buffer only for long-shelf items (`shelf_life > 21` days)**: If truck space and budget still remain after Pass 2, Pass 3 orders up to 2 extra weeks (`min(cycle_days + 14, shelf_life)`) only for items lasting more than 3 weeks, prioritizing longest `shelf_life` first.
9. **Cycle simulation rules (`approve_restock_cycle`)**: Realized customer demand fluctuates randomly by ±15% (`random.uniform(0.85, 1.15)`), sales rate updates via a 3-cycle moving average (`MOVING_AVG_WINDOW = 3`), and short-lived perishables (`0 < shelf_life < cycle_days`) expire to `0` stock at cycle end while longer-lived items carry unsold units forward.

---

## 4. Pseudocode (Matching Final Code)

```text
FUNCTION score_items(items, budget, cycle_days, alpha):
    FOR each item in items:
        demand = item.sales_per_day + item.asks_per_day
        budget_pct = (item.cost / budget) * 100   (0 if budget <= 0)
        profit_score = item.profit / budget_pct   (0 if budget_pct <= 0)
        STORE demand in raw_customer, profit_score in raw_profit

    norm_customer = min_max_normalize(raw_customer)
    norm_profit   = min_max_normalize(raw_profit)

    scored = []
    FOR idx from 0 to len(items) - 1:
        score = alpha * norm_customer[idx] + (1 - alpha) * norm_profit[idx]
        effective_days = min(cycle_days, item.shelf_life) if item.shelf_life > 0 else cycle_days
        needed = max(0, round(effective_days * demand) - item.current_stock)
        min_needed = min(needed, max(0, item.min_stock - item.current_stock))
        APPEND item record (with score, needed, min_needed) to scored

    SORT scored descending by (score, demand_per_day)
    RETURN scored


FUNCTION calculate_restock(items, truck_capacity, budget, cycle_days, alpha):
    IF items is empty OR budget <= 0 OR truck_capacity <= 0:
        RETURN empty plan and zeroed summary

    scored = score_items(items, budget, cycle_days, alpha)
    remaining_space = truck_capacity
    remaining_budget = budget

    # Pass 1: Minimum floor in priority score order
    FOR each entry in scored:
        qty = min(entry.min_needed, remaining_space, floor(remaining_budget / entry.cost))
        entry.min_restock_qty = qty
        UPDATE remaining_space and remaining_budget

    # Pass 2: Remaining cycle demand in priority score order
    FOR each entry in scored:
        extra_needed = entry.needed - entry.min_restock_qty
        qty = min(extra_needed, remaining_space, floor(remaining_budget / entry.cost))
        entry.extra_restock_qty = qty
        UPDATE remaining_space and remaining_budget

    # Pass 3: Up to 2-week buffer if space & budget remain (shelf_life > 21 days)
    IF remaining_space > 0 AND remaining_budget > 0:
        SORT scored descending by (shelf_life, score) into buffer_candidates
        FOR each entry in buffer_candidates:
            IF remaining_space <= 0 OR remaining_budget <= 0: BREAK
            IF entry.shelf_life <= 21: CONTINUE
            max_cover = min(cycle_days + 14, entry.shelf_life)
            buffer_needed = max(0, round(max_cover * entry.demand_per_day) - entry.current_stock - (min_restock_qty + extra_restock_qty))
            qty = min(buffer_needed, remaining_space, floor(remaining_budget / entry.cost))
            entry.buffer_restock_qty = qty
            UPDATE remaining_space and remaining_budget

    TOTAL restock_qty, cost, profit, expected_sales and assign status labels
    RETURN plan and summary


FUNCTION approve_restock_cycle(items, truck_capacity, budget, cycle_days, alpha):
    plan = calculate_restock(...)
    FOR each item in items:
        available = item.current_stock + plan[item].restock_qty
        simulated_demand = round(demand_per_day * effective_days * random(0.85, 1.15))
        sold = min(available, max(0, simulated_demand))
        UPDATE 3-cycle moving average sales_per_day using (sold / effective_days)
        IF restock_qty > 0: set asks_per_day = 0
        IF 0 < shelf_life < cycle_days: set current_stock = 0 ELSE available - sold
    APPEND new cycle row to history.txt
```

---

## 5. Methods Chosen, Order of Operations & Complexity Comparison

### Methods Used & Why
1. **Min-Max Normalization + Weighted Linear Score (`α`)**: Required because customer demand (`units/day`) and profit efficiency (`₹ per 1% budget`) live on completely different numeric scales; min-max scaling keeps both in `[0, 1]` so `α` behaves predictably.
2. **Greedy Algorithm + `sorted()` (Python Timsort)**:
   - Every unit is divisible (partial restocking of an item's needed quantity is allowed) and all units occupy 1 slot on the truck, so sorting items by priority score and greedily taking up to capacity/budget in passes directly satisfies our 3-tier business rules (min floor → cycle demand → long-shelf buffer).
3. **3-Cycle Moving Average**: Smooths out ±15% weekly demand spikes instead of overreacting to a single unusual week.

### Order of Operations in `calculate_restock` (`n` = number of items)
1. Compute raw metrics & min-max bounds: `O(n)`
2. Normalize & compute scores/needs: `O(n)`
3. Sort items by `(score, demand_per_day)`: `O(n log n)`
4. Pass 1 loop (min floor): `O(n)`
5. Pass 2 loop (cycle demand): `O(n)`
6. Pass 3 sort by `(shelf_life, score)` + loop: `O(n log n) + O(n)`
7. Totals & status loop: `O(n)`
- **Total Time Complexity**: `O(n log n)` (dominated by sorting)
- **Total Space Complexity**: `O(n)` (stores the list of `n` item dictionaries)

### Comparison Against Alternative Approaches

| Method | Time Complexity | Space Complexity | Why Chosen / Why Rejected |
|---|---|---|---|
| **Brute Force (all combinations)** | `O(2^n)` (or worse across unit quantities) | `O(n)` | Exponentially slow as store catalog grows; impractical beyond ~20 items. |
| **0/1 Knapsack (Recursion)** | `O(2^n)` | `O(n)` (call stack) | Re-evaluates overlapping subproblems and forces all-or-nothing orders per item instead of partial restocking. |
| **Multi-Constraint 0/1 Knapsack (Dynamic Programming)** | `O(n * W * B)` | `O(n * W * B)` | With *two* simultaneous capacities (truck space `W` and rupee budget `B`), a 3D DP table scales with budget size and doesn't cleanly separate Pass 1 safety floors from Pass 3 buffer rules. |
| **Greedy + Bubble / Selection Sort** | `O(n^2)` | `O(n)` | Quadratic sorting is slower than built-in `sorted()` as `n` increases. |
| **Weighted Greedy + `sorted()` (Chosen)** | **`O(n log n)`** | **`O(n)`** | Fast, easy to tune via `α`, naturally supports partial unit fills, and enforces Passes 1 → 2 → 3 cleanly. |

---

## 6. Normal & Edge Case Demo Results (`python restock.py --demo`)

* **Normal Case 1 (`alpha=0.50`, Truck=`200`, Budget=`₹1000.0`)**: Fills `200/200` units (`₹717.2/₹1000.0`, Expected Profit `₹404.9`). Full restock for top-ranked Organic Bananas (`47`), Coffee Beans (`29`), Sourdough Bread (`20`), Olive Oil (`17`); partial for Greek Yogurt (`46/51`); Min Only for Fresh Spinach (`10`), Whole Milk (`17`), Eggs (`14`); Skipped for Cheddar Cheese (`0`) and Orange Juice (`0`).
* **Normal Case 2 (`alpha=0.00` Profit Priority, Truck=`200`, Budget=`₹450.0`)**: Tight budget shifts rank #1 to Olive Oil (`1.000`, `17`), Coffee Beans (`18/29`), Cheddar Cheese (`1/34`), plus Pass 1 minimum floors only for remaining floor items → `108/200` units, `₹449.2/₹450.0` budget, Expected Profit `₹256.3`.
* **Normal Case 3 (`alpha=0.50`, Truck=`500`, Budget=`₹5000.0`)**: Surplus capacity lets Pass 1 & 2 finish all 10 items and triggers Pass 3 buffer for `shelf_life > 21` days (`Coffee Beans` +`70` buffer = `99`, `Olive Oil` +`42` buffer = `59`) → `500/500` units, `₹2172.3/₹5000.0`, Expected Profit `₹1247.25`.
* **Edge Case 1A / 1B (Zero Truck Capacity `0` & Zero Budget `₹0`)**: Returns `0` restocked units and a valid zeroed summary without crashing.
* **Edge Case 2 (Empty Items List `[]`)**: Exits cleanly with `0` units and zeroed summary.
* **Edge Case 3 (`1`-Day Shelf Life, Over-Stocked & Zero-Demand)**:
  * `Fresh Berries` (`sales=5/day`, `min_stock=15`, `shelf_life=1`) orders only `5` units (`effective_days = 1`), preventing 10 units of spoilage.
  * `Bottled Water` (`sales=4/day`, `current_stock=40`, `shelf_life=365`) has `Need=0` for the 7-day cycle, then receives `44` buffer units in Pass 3 (`21 * 4 - 40`) using remaining truck space.
  * `Specialty Spice` (`sales=0`, `asks=0`, `min_stock=5`) stays at `0` (`Stock Sufficient`) because `needed = 0`.

---

## 7. AI Usage

- **Written by our team (using ATP course concepts):** Problem definition, assumptions, demand + profit efficiency scoring formula, `α` trade-off, 3-pass greedy allocation rules (min floor → cycle demand → 2-week buffer), moving-average simulation, all core Python modules (`inventory_data/`, `priority_scoring/`, `restock_allocator/`, `cycle_simulator/`), CLI/demo cases, pseudocode, and time/space complexity analysis.
- **Built with AI assistance (UI & concepts outside our ATP syllabus):**
  - The optional browser frontend (`web_interface/interface.html` — HTML, CSS, JavaScript, and the 2-panel SVG charts).
  - The local HTTP web-server wrapper (`web_interface/routes.py` and `web_interface/server.py` using `http.server`, `json`, `threading.Lock`, `webbrowser`) and non-syllabus helpers (`__file__` path lookup, `open()`/`close()` CSV text parsing where `pandas` wasn't available, `sys.argv` flags, and initial sample rows in `history.txt`).

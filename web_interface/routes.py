# HTTP routes connecting interface.html to the GreenCart Python modules

from http.server import BaseHTTPRequestHandler
import json
import threading

from cycle_simulator.cycle_updater import STATE, approve_restock_cycle, reset_state
from inventory_data.history_store import load_history
from inventory_data.store_config import ALPHA, BUDGET, CYCLE_DAYS, PROJECT_DIR, TRUCK_CAPACITY
from restock_allocator.greedy_allocator import calculate_restock

INTERFACE_FILE = PROJECT_DIR + "/web_interface/interface.html"
STATE_LOCK = threading.Lock()


class RestockHandler(BaseHTTPRequestHandler):
    def _send_bytes(self, content, content_type, status=200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _send_json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
        self._send_bytes(body, "application/json; charset=utf-8", status)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html", "/interface.html"):
            f = open(INTERFACE_FILE, "rb")
            content = f.read()
            f.close()
            self._send_bytes(content, "text/html; charset=utf-8")
        elif path == "/api/defaults":
            with STATE_LOCK:
                self._send_json({
                    "truck_capacity": TRUCK_CAPACITY,
                    "budget": BUDGET,
                    "cycle_days": CYCLE_DAYS,
                    "alpha": ALPHA,
                    "items": STATE["items"],
                })
        elif path == "/api/history":
            self._send_json({"history": load_history()})
        else:
            self._send_json({"error": "Not found"}, status=404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}

        if self.path == "/api/restock":
            with STATE_LOCK:
                items = payload.get("items", STATE["items"])
                result = calculate_restock(
                    items=items,
                    truck_capacity=int(payload.get("truck_capacity", TRUCK_CAPACITY)),
                    budget=float(payload.get("budget", BUDGET)),
                    cycle_days=int(payload.get("cycle_days", CYCLE_DAYS)),
                    alpha=float(payload.get("alpha", ALPHA)),
                )
            self._send_json(result)
        elif self.path == "/api/approve":
            with STATE_LOCK:
                if "items" in payload:
                    STATE["items"] = payload["items"]
                out = approve_restock_cycle(
                    items=STATE["items"],
                    truck_capacity=int(payload.get("truck_capacity", TRUCK_CAPACITY)),
                    budget=float(payload.get("budget", BUDGET)),
                    cycle_days=int(payload.get("cycle_days", CYCLE_DAYS)),
                    alpha=float(payload.get("alpha", ALPHA)),
                )
            self._send_json(out)
        elif self.path == "/api/reset":
            with STATE_LOCK:
                out = reset_state()
            self._send_json(out)
        else:
            self._send_json({"error": "Not found"}, status=404)

    def log_message(self, format, *args):
        pass
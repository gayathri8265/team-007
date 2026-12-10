"""GreenCart — Store Restocking System launcher.

Run `python restock.py` to launch the local web interface,
`python restock.py --cli` to print the default restock plan, or
`python restock.py --demo` to run normal and edge-case demos.
"""

import sys

norm_path = __file__.replace("\\", "/")
path_parts = norm_path.split("/")
if len(path_parts) > 1:
    PROJECT_DIR = "/".join(path_parts[:-1])
    if PROJECT_DIR == "":
        PROJECT_DIR = "/"
else:
    PROJECT_DIR = "."

if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

from cycle_simulator.cli_and_demos import run_cli, run_demos
from web_interface.server import start_server


if __name__ == "__main__":
    if "--cli" in sys.argv:
        run_cli()
    elif "--demo" in sys.argv:
        run_demos()
    else:
        start_server(port=8000)
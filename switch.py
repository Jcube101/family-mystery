"""The switch that opens and closes the lines, so that nothing is spent while nobody is working on this.

python switch.py on
python switch.py off
python switch.py status

It covers phone calls in, phone calls out and browser calls. It is also at /switch on the app's address,
behind SWITCH_PASSWORD. Without a saved state, or with one we can't read, the lines are closed.
"""

import argparse
import json
from pathlib import Path

STATE = Path(__file__).parent / "switch.json"


def is_open() -> bool:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))["open"] is True
    except (OSError, ValueError, KeyError, TypeError):
        return False


def turn(on: bool) -> None:
    # Swapped in whole, so that a call never reads half a file.
    fresh = STATE.with_suffix(".tmp")
    fresh.write_text(json.dumps({"open": on}), encoding="utf-8")
    fresh.replace(STATE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Open or close the lines.")
    parser.add_argument("to", choices=["on", "off", "status"])
    args = parser.parse_args()
    if args.to != "status":
        turn(args.to == "on")
    print("The lines are open." if is_open() else "The lines are closed. Calls in progress end within seconds.")

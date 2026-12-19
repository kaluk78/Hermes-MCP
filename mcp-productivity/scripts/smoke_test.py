"""Smoke test for productivity MCP helpers (no Hermes)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from hermes_productivity_mcp.server import _load_dotenv_if_present  # noqa: E402

_load_dotenv_if_present()

from hermes_productivity_mcp.calendar_rules import (  # noqa: E402
    days_in_month,
    weekend_days,
)
from hermes_productivity_mcp.sheets import (  # noqa: E402
    create_month_worksheet,
    list_month_tabs,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sheet", default="javascript")
    parser.add_argument("--create", nargs=2, type=int, metavar=("YEAR", "MONTH"))
    args = parser.parse_args()

    print("Feb 2027 days:", days_in_month(2027, 2))
    print("Feb 2027 weekends:", weekend_days(2027, 2))
    print(json.dumps(list_month_tabs(args.sheet), indent=2))
    if args.create:
        year, month = args.create
        print(json.dumps(create_month_worksheet(year=year, month=month, sheet=args.sheet), indent=2))


if __name__ == "__main__":
    main()

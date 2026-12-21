"""Smoke test: read company mobile devices from HRMS. No Hermes."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from hermes_sim_mcp.server import _load_dotenv_if_present  # noqa: E402

_load_dotenv_if_present()

from hermes_sim_mcp.devices import (  # noqa: E402
    list_company_devices,
    list_due_company_devices,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--search", default="")
    parser.add_argument("--due-year", type=int)
    parser.add_argument("--due-month", type=int)
    args = parser.parse_args()
    if args.due_year is not None or args.due_month is not None:
        print(
            json.dumps(
                list_due_company_devices(year=args.due_year, month=args.due_month),
                indent=2,
            )
        )
        return
    print(json.dumps(list_company_devices(args.search), indent=2))


if __name__ == "__main__":
    main()

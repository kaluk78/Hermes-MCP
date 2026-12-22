"""Smoke test: read HRMS people events. No Hermes."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from hermes_hr_calendar_mcp.server import _load_dotenv_if_present  # noqa: E402

_load_dotenv_if_present()

from hermes_hr_calendar_mcp.events import (  # noqa: E402
    list_month_people_events,
    list_upcoming_people_events,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--year", type=int, default=0)
    parser.add_argument("--month", type=int, default=0)
    parser.add_argument("--date", default="")
    parser.add_argument("--type", default="all")
    parser.add_argument("--upcoming", action="store_true")
    args = parser.parse_args()
    if args.upcoming:
        data = list_upcoming_people_events(event_type=args.type)
    else:
        data = list_month_people_events(
            year=None if not args.year else args.year,
            month=None if not args.month else args.month,
            date=args.date,
            event_type=args.type,
        )
    print(
        json.dumps(
            {
                "period": data.get("period"),
                "counts": data.get("counts"),
                "digest": data.get("digest"),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

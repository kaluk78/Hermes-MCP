"""stdio MCP server: HRMS birthday and work-anniversary read tools."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from .events import list_month_people_events as fetch_month_people_events
from .events import list_upcoming_people_events as fetch_upcoming_people_events
from .hrms_client import HrCalendarHrmsError

mcp = FastMCP(
    "hermes-hr-calendar",
    instructions=(
        "Dedicated MCP for HRMS birthday and work-anniversary extracts. "
        "Use list_month_people_events for a full calendar month, including dates already passed. "
        "Use list_upcoming_people_events for upcoming / coming / remaining / from today. "
        "The upcoming tool always starts from today in Asia/Kolkata and does not need a date argument. "
        "Pass year=0 and month=0 to use the current month in Asia/Kolkata via HRMS. "
        "Reply with the digest text from the tool. "
        "Do not use salary, productivity, or SIM tools, and do not edit Google Sheets."
    ),
)


def _load_dotenv_if_present() -> None:
    root = Path(__file__).resolve().parents[2]
    env_path = root / ".env"
    if not env_path.is_file():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv_if_present()
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)


def _ok(data: Any) -> str:
    return json.dumps(data, indent=2, default=str)


def _err(message: str, **extra: Any) -> str:
    return json.dumps({"ok": False, "error": message, **extra}, indent=2, default=str)


@mcp.tool()
def list_month_people_events(
    year: int = 0,
    month: int = 0,
    date: str = "",
    type: str = "all",
) -> str:
    """List HRMS birthdays and work anniversaries for a month.

    year/month: optional. Pass 0 to use the current HRMS calendar month.
    date: optional YYYY-MM-DD or today. When set, HRMS returns that day through month end.
    Use date=today for upcoming / coming / remaining / from today.
    Leave date empty for a full-month list, including dates already passed.
    type: all, birthdays, or anniversaries.
    Read-only. Returns period, counts, lists, and a Slack-ready digest.
    """
    try:
        data = fetch_month_people_events(
            year=None if not year else year,
            month=None if not month else month,
            date=date,
            event_type=type,
        )
        return _ok({"ok": True, **data})
    except HrCalendarHrmsError as exc:
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


@mcp.tool()
def list_upcoming_people_events(type: str = "all") -> str:
    """List upcoming HRMS birthdays and work anniversaries from today through month end.

    Use this tool for upcoming, coming, remaining, next, or from today.
    Do not use this tool for a full-month digest such as December people events.
    type: all, birthdays, or anniversaries.
    Read-only. Always starts from today in Asia/Kolkata. No date argument is needed.
    """
    try:
        data = fetch_upcoming_people_events(event_type=type)
        return _ok({"ok": True, **data})
    except HrCalendarHrmsError as exc:
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

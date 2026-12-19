"""stdio MCP server: productivity month-tab tools."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from .calendar_rules import days_in_month, month_name, weekend_days
from .sheets import (
    ProductivitySheetsError,
    create_month_worksheet,
    list_configured_sheets,
    list_month_tabs,
)

mcp = FastMCP(
    "hermes-productivity",
    instructions=(
        "Dedicated MCP for productivity Google Sheet month tabs. "
        "Duplicate the previous month worksheet, keep header and Total, "
        "clear monthly data, and apply the new month calendar dates and weekend strips. "
        "Do not edit the salary workbook."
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


def _ok(data: Any) -> str:
    return json.dumps(data, indent=2, default=str)


def _err(message: str, **extra: Any) -> str:
    return json.dumps({"ok": False, "error": message, **extra}, indent=2, default=str)


@mcp.tool()
def list_productivity_sheets() -> str:
    """List configured productivity workbooks (Javascript, Python, ...)."""
    try:
        data = list_configured_sheets()
        return _ok({"ok": True, **data})
    except ProductivitySheetsError as exc:
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


@mcp.tool()
def list_productivity_month_tabs(sheet: str) -> str:
    """List worksheet tabs in one productivity spreadsheet.

    sheet: javascript or python (full workbook title also accepted).
    """
    try:
        data = list_month_tabs(sheet)
        return _ok({"ok": True, **data})
    except ProductivitySheetsError as exc:
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


@mcp.tool()
def preview_month_calendar(year: int, month: int) -> str:
    """Preview day count and Saturday/Sunday weekend days for a month. No sheet write."""
    try:
        return _ok(
            {
                "ok": True,
                "year": year,
                "month": month,
                "month_name": month_name(month),
                "days": days_in_month(year, month),
                "weekend_days": weekend_days(year, month),
                "rule": "Saturday and Sunday are weekend strips; Mon-Fri are working rows",
            }
        )
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


@mcp.tool()
def create_productivity_month_sheet(year: int, month: int, sheet: str) -> str:
    """Create a new productivity month tab from the previous month.

    sheet: javascript or python (full workbook title also accepted).
    Duplicates the previous month tab, renames it, moves it to the left,
    keeps header and Total, clears monthly data, updates column A dates,
    adjusts day rows, retargets Total formulas, and applies Saturday/Sunday
    weekend formatting. January is not created by this tool.
    """
    try:
        result = create_month_worksheet(year=year, month=month, sheet=sheet)
        return _ok({"ok": True, **result})
    except ProductivitySheetsError as exc:
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

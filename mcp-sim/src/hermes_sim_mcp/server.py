"""stdio MCP server: company mobile device / SIM read tools."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from .devices import list_company_devices, list_due_company_devices
from .hrms_client import SimHrmsError

mcp = FastMCP(
    "hermes-sim",
    instructions=(
        "Dedicated MCP for company mobile device and SIM data from HRMS. "
        "Use list_company_mobile_devices for the full list. "
        "Use list_due_company_mobile_devices for SIMs whose due_date falls in a month. "
        "recharge_date is the last recharge date, not the due date. "
        "due_date is the separate HRMS due date. "
        "Do not use salary tools, do not edit Google Sheets, "
        "and do not recharge or update HRMS from this server."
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
def list_company_mobile_devices(search: str = "") -> str:
    """List company mobile devices and SIM records from HRMS.

    search: optional text filter (number, provider, owner, device, profile).
    Read-only. recharge_date is the last recharge date. due_date is the HRMS due date.
    Does not recharge.
    """
    try:
        data = list_company_devices(search)
        return _ok({"ok": True, **data})
    except SimHrmsError as exc:
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


@mcp.tool()
def list_due_company_mobile_devices(year: int = 0, month: int = 0) -> str:
    """List SIMs whose Due Date falls in a calendar month.

    year/month: optional. Pass 0 to use the current calendar month.
    Example: SIMs that need recharge in December 2026 → year=2026, month=12.
    Includes only due_date in that month. Does not recharge.
    """
    try:
        data = list_due_company_devices(
            year=None if not year else year,
            month=None if not month else month,
        )
        return _ok({"ok": True, **data})
    except SimHrmsError as exc:
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

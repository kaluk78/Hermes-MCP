"""stdio MCP server: DGVCL electricity balance and UPI QR handoff."""

from __future__ import annotations

import asyncio
import json
import logging
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable

from mcp.server.fastmcp import FastMCP

from .portal import ElectricityPortalError, run_check, wait_for_receipt

# Playwright sync API cannot start inside FastMCP's asyncio loop.
# One worker keeps the open browser session on the same thread for the receipt wait.
_PLAYWRIGHT_EXECUTOR = ThreadPoolExecutor(
    max_workers=1,
    thread_name_prefix="electricity-playwright",
)

mcp = FastMCP(
    "hermes-electricity",
    instructions=(
        "Dedicated MCP for the DGVCL electricity balance check and UPI top-up handoff. "
        "Call run_electricity_check to read the balance and screenshot it. "
        "If extra balance is below the configured minimum, that tool also prepares the UPI QR. "
        "Then call wait_electricity_receipt after the person pays. "
        "Do not complete the UPI payment. "
        "Do not use salary, productivity, SIM, or HR calendar tools."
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


def _ok(data: Any) -> str:
    return json.dumps(data, indent=2, default=str)


def _err(message: str, **extra: Any) -> str:
    return json.dumps({"ok": False, "error": message, **extra}, indent=2, default=str)


async def _run_on_playwright_thread(fn: Callable[[], Any]) -> Any:
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(_PLAYWRIGHT_EXECUTOR, fn)


@mcp.tool()
async def run_electricity_check() -> str:
    """Check the DGVCL electricity extra balance and screenshot it.

    Consumer number, mobile number, minimum extra balance, and recharge amount
    come from mcp-electricity/.env. If extra balance is below the minimum, this
    also prepares the UPI QR and returns the QR screenshot path. It does not pay.
    """
    try:
        result = await _run_on_playwright_thread(run_check)
        return _ok({"ok": True, **result})
    except ElectricityPortalError as exc:
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


@mcp.tool()
async def wait_electricity_receipt() -> str:
    """Wait for the DGVCL payment success page after the UPI QR was shared.

    Call this only after run_electricity_check returned payment_required=true.
    Returns the receipt screenshot and PDF paths when payment succeeds.
    """
    try:
        result = await _run_on_playwright_thread(wait_for_receipt)
        return _ok({"ok": True, **result})
    except ElectricityPortalError as exc:
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

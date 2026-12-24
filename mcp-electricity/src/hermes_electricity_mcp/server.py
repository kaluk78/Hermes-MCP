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

from .portal import ElectricityPortalError, run_check, run_recharge, wait_for_receipt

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
        "Call run_electricity_check to read the balance only. It does not prepare a QR. "
        "Call recharge_electricity only when the user asks to recharge. "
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
async def run_electricity_check(consumer_number: str = "") -> str:
    """Check the DGVCL electricity extra balance and screenshot it.

    This only checks the balance. It does not prepare a UPI QR.
    Leave consumer_number empty to use the default consumer from mcp-electricity/.env.
    Pass consumer_number only when the user gives a different consumer number.
    """
    try:
        result = await _run_on_playwright_thread(lambda: run_check(consumer_number))
        return _ok({"ok": True, **result})
    except ElectricityPortalError as exc:
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


@mcp.tool()
async def recharge_electricity(
    amount: float = 0,
    consumer_number: str = "",
    mobile_number: str = "",
) -> str:
    """Prepare a DGVCL UPI QR when the user asks to recharge.

    Leave amount 0 to use the default recharge amount. If extra balance is at or
    above the minimum and amount is 0, no QR is prepared.
    A custom amount prepares a QR even when recharge is not needed.
    Leave consumer_number and mobile_number empty to use the defaults from .env.
    It does not pay.
    """
    try:
        result = await _run_on_playwright_thread(
            lambda: run_recharge(amount, consumer_number, mobile_number)
        )
        return _ok({"ok": True, **result})
    except ElectricityPortalError as exc:
        shot = getattr(exc, "screenshot", "")
        if shot:
            return _err(str(exc), screenshot=shot, attachments=[shot])
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


@mcp.tool()
async def wait_electricity_receipt() -> str:
    """Wait for the DGVCL payment success page after the UPI QR was shared.

    Call this only after recharge_electricity returned qr_started=true.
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

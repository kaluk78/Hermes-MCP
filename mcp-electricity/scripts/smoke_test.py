"""Smoke test: read DGVCL balance only. Does not start a payment."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from hermes_electricity_mcp.server import _load_dotenv_if_present  # noqa: E402

_load_dotenv_if_present()

from hermes_electricity_mcp.config import load_config  # noqa: E402
from hermes_electricity_mcp.portal import _open_balance_page, close_session  # noqa: E402
from hermes_electricity_mcp.rules import payment_required  # noqa: E402


def main() -> None:
    config = load_config()
    session = _open_balance_page(config)
    try:
        needed = payment_required(session.extra, config.min_extra_balance)
        print(
            json.dumps(
                {
                    "outstanding_amount": session.outstanding_amount,
                    "extra_balance": session.extra,
                    "minimum_extra_balance": config.min_extra_balance,
                    "payment_required": needed,
                    "recharge_amount": config.recharge_amount if needed else 0,
                    "balance_screenshot": session.balance_screenshot,
                },
                indent=2,
            )
        )
    finally:
        session.browser.close()
        session.playwright.stop()


if __name__ == "__main__":
    main()

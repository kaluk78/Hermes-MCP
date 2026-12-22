"""Load DGVCL electricity settings from the environment."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class ElectricityConfig:
    portal_url: str
    consumer_number: str
    mobile_number: str
    min_extra_balance: float
    recharge_amount: float
    headless: bool
    payment_wait_seconds: int


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"{name} is not set in mcp-electricity/.env")
    return value


def load_config() -> ElectricityConfig:
    return ElectricityConfig(
        portal_url=os.environ.get(
            "DGVCL_PORTAL_URL",
            "https://dgvclsmartmeter.dgvclinfra.in/portal/",
        ).strip(),
        consumer_number=_required("DGVCL_CONSUMER_NUMBER"),
        mobile_number=_required("DGVCL_MOBILE_NUMBER"),
        min_extra_balance=float(os.environ.get("ELECTRICITY_MIN_EXTRA_BALANCE", "12000")),
        recharge_amount=float(os.environ.get("ELECTRICITY_RECHARGE_AMOUNT", "1")),
        headless=os.environ.get("ELECTRICITY_HEADLESS", "true").strip().lower()
        not in {"0", "false", "no"},
        payment_wait_seconds=int(os.environ.get("ELECTRICITY_PAYMENT_WAIT_SECONDS", "360")),
    )

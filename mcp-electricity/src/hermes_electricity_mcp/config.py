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


def _digits(value: str, label: str) -> str:
    text = "".join(ch for ch in value if ch.isdigit())
    if not text:
        raise RuntimeError(f"{label} must be a number.")
    return text


def load_config(consumer_number: str = "", mobile_number: str = "") -> ElectricityConfig:
    consumer = consumer_number.strip() or _required("DGVCL_CONSUMER_NUMBER")
    mobile = mobile_number.strip() or _required("DGVCL_MOBILE_NUMBER")
    return ElectricityConfig(
        portal_url=os.environ.get(
            "DGVCL_PORTAL_URL",
            "https://dgvclsmartmeter.dgvclinfra.in/portal/",
        ).strip(),
        consumer_number=_digits(consumer, "Consumer number"),
        mobile_number=_digits(mobile, "Mobile number"),
        min_extra_balance=float(os.environ.get("ELECTRICITY_MIN_EXTRA_BALANCE", "7000")),
        recharge_amount=float(os.environ.get("ELECTRICITY_RECHARGE_AMOUNT", "10000")),
        headless=os.environ.get("ELECTRICITY_HEADLESS", "true").strip().lower()
        not in {"0", "false", "no"},
        payment_wait_seconds=int(os.environ.get("ELECTRICITY_PAYMENT_WAIT_SECONDS", "360")),
    )

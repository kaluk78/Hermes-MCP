"""Normalize HRMS company mobile device records for Hermes."""

from __future__ import annotations

from datetime import date
from typing import Any

from .hrms_client import SimHrmsClient, SimHrmsError


def _text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def normalize_device(item: dict[str, Any]) -> dict[str, str]:
    raw_id = item.get("id") or item.get("_id") or ""
    return {
        "id": _text(raw_id),
        "profile": _text(item.get("profile")),
        "mobile_number": _text(item.get("mobileNumber") or item.get("mobile")),
        "provider": _text(item.get("provider")),
        "owner": _text(item.get("owner")),
        "device_name": _text(item.get("deviceName")),
        "sim": _text(item.get("sim")),
        "wp": _text(item.get("wp")),
        "recharge_date": _text(item.get("recharge")),
        "due_date": _text(item.get("dueDate")),
        "type": _text(item.get("type")),
        "dnd": _text(item.get("dnd")),
        "location": _text(item.get("location")),
        "notes": _text(item.get("notes")),
    }


def list_company_devices(search: str = "") -> dict[str, Any]:
    payload = SimHrmsClient().list_mobile_devices(search)
    devices = [normalize_device(item) for item in payload["items"]]
    return {
        "count": len(devices),
        "search": (search or "").strip() or None,
        "devices": devices,
        "note": (
            "Read-only HRMS list. recharge_date is the last recharge date. "
            "due_date is the plan last valid day from HRMS. "
            "This step does not recharge."
        ),
    }


def _parse_due_date(value: str) -> date | None:
    raw = _text(value)
    if len(raw) != 10 or raw[4] != "-" or raw[7] != "-":
        return None
    try:
        year, month, day = (int(part) for part in raw.split("-"))
        return date(year, month, day)
    except ValueError:
        return None


def list_due_company_devices(
    year: int | None = None,
    month: int | None = None,
) -> dict[str, Any]:
    """Return SIMs whose HRMS due_date falls in the given calendar month."""
    today = date.today()
    target_year = int(year) if year is not None else today.year
    target_month = int(month) if month is not None else today.month
    if target_month < 1 or target_month > 12:
        raise SimHrmsError("month must be 1-12")
    if target_year < 2000 or target_year > 2100:
        raise SimHrmsError("year looks invalid")

    all_devices = list_company_devices()["devices"]
    due_devices: list[dict[str, str]] = []
    skipped_no_due = 0
    for device in all_devices:
        due = _parse_due_date(device.get("due_date", ""))
        if due is None:
            skipped_no_due += 1
            continue
        if due.year == target_year and due.month == target_month:
            due_devices.append(device)

    due_devices.sort(key=lambda item: item.get("due_date") or "")
    return {
        "count": len(due_devices),
        "year": target_year,
        "month": target_month,
        "month_label": date(target_year, target_month, 1).strftime("%B %Y"),
        "total_devices_checked": len(all_devices),
        "skipped_missing_due_date": skipped_no_due,
        "devices": due_devices,
        "rule": (
            "Include only SIMs whose due_date falls in the requested calendar month. "
            "recharge_date is the last recharge date; due_date is the plan last valid day."
        ),
        "note": "Read-only due report. This step does not recharge.",
    }

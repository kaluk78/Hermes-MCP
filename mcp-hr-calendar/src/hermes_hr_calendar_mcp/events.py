"""Normalize HRMS people-events payloads for Hermes."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from .hrms_client import HrCalendarHrmsClient, HrCalendarHrmsError

HRMS_TZ = timezone(timedelta(hours=5, minutes=30))

ALLOWED_TYPES = {
    "all",
    "birthday",
    "birthdays",
    "anniversary",
    "anniversaries",
    "work_anniversary",
    "work_anniversaries",
    "work-anniversary",
    "work-anniversaries",
}


def _text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def today_in_hrms_tz() -> str:
    return datetime.now(HRMS_TZ).date().isoformat()


def resolve_event_date(date: str = "") -> str:
    raw = _text(date)
    if raw.lower() in {"today", "aaj"}:
        return today_in_hrms_tz()
    return raw


def _as_list(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _normalize_event(item: dict[str, Any]) -> dict[str, Any]:
    normalized = {
        "employeeId": _text(item.get("employeeId")),
        "employeeIdLogical": _text(item.get("employeeIdLogical")) or None,
        "userCode": _text(item.get("userCode")) or None,
        "slackId": _text(item.get("slackId")) or None,
        "name": _text(item.get("name")),
        "department": _text(item.get("department")) or None,
        "position": _text(item.get("position")) or None,
        "date": _text(item.get("date")),
        "day": item.get("day"),
        "dateLabel": _text(item.get("dateLabel")),
        "line": _text(item.get("line")),
    }
    if "dateOfBirth" in item:
        normalized["dateOfBirth"] = _text(item.get("dateOfBirth")) or None
    if "joiningDate" in item:
        normalized["joiningDate"] = _text(item.get("joiningDate")) or None
        normalized["joiningDateSource"] = _text(item.get("joiningDateSource")) or None
        normalized["years"] = item.get("years")
        normalized["yearsLabel"] = _text(item.get("yearsLabel")) or None
    return normalized


def list_month_people_events(
    year: int | None = None,
    month: int | None = None,
    date: str = "",
    event_type: str = "all",
) -> dict[str, Any]:
    if month is not None and (month < 1 or month > 12):
        raise HrCalendarHrmsError("month must be 1-12")
    if year is not None and (year < 1900 or year > 2100):
        raise HrCalendarHrmsError("year must be between 1900 and 2100")

    kind = (event_type or "all").strip() or "all"
    if kind.lower().replace(" ", "_") not in ALLOWED_TYPES and kind.lower() not in ALLOWED_TYPES:
        raise HrCalendarHrmsError("type must be all, birthdays, or anniversaries")

    payload = HrCalendarHrmsClient().list_people_events(
        month=month,
        year=year,
        date=resolve_event_date(date),
        event_type=kind,
    )
    period = payload.get("period") if isinstance(payload.get("period"), dict) else {}
    birthdays = [_normalize_event(item) for item in _as_list(payload.get("birthdays"))]
    anniversaries = [_normalize_event(item) for item in _as_list(payload.get("workAnniversaries"))]
    counts = payload.get("counts") if isinstance(payload.get("counts"), dict) else {}
    digest = _text(payload.get("digest"))
    return {
        "period": period,
        "counts": {
            "birthdays": int(counts.get("birthdays") or len(birthdays)),
            "workAnniversaries": int(counts.get("workAnniversaries") or len(anniversaries)),
        },
        "birthdays": birthdays,
        "workAnniversaries": anniversaries,
        "digest": digest,
        "note": (
            "Read-only HRMS extract. digest is the Slack-ready month text. "
            "date filters from that day through month end. This step does not post to Slack."
        ),
    }


def list_upcoming_people_events(event_type: str = "all") -> dict[str, Any]:
    data = list_month_people_events(
        year=None,
        month=None,
        date="today",
        event_type=event_type,
    )
    data["note"] = (
        "Read-only HRMS extract from today through the end of the current month. "
        "digest is the Slack-ready upcoming text. This step does not post to Slack."
    )
    return data

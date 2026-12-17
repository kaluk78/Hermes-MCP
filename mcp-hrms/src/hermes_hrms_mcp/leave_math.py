"""Split approved leave into sheet Leave (Days) vs Leave (Hours)."""

from __future__ import annotations

from datetime import datetime
from typing import Any


def _parse_leave_dt(value: Any) -> datetime | None:
    if value is None or value == "":
        return None
    text = str(value).strip()
    for fmt in ("%d-%m-%Y %H:%M", "%Y-%m-%d %H:%M", "%d-%m-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return None


def _is_hourly(leave: dict[str, Any]) -> bool:
    duration = str(leave.get("leaveTimeDuration") or "full_day").strip().lower()
    return duration == "hourly"


def _hourly_hours(leave: dict[str, Any]) -> float:
    sh = leave.get("startHour")
    eh = leave.get("endHour")
    if sh is not None and eh is not None:
        try:
            hours = float(eh) - float(sh)
            return max(round(hours, 2), 0.0)
        except (TypeError, ValueError):
            pass
    start = _parse_leave_dt(leave.get("start_date_time"))
    end = _parse_leave_dt(leave.get("end_date_time"))
    if start and end and end > start:
        return round((end - start).total_seconds() / 3600.0, 2)
    return 0.0


def _day_units(leave: dict[str, Any], range_start: datetime, range_end: datetime) -> float:
    duration = str(leave.get("leaveTimeDuration") or "full_day").strip().lower()
    if duration in ("first_half", "second_half"):
        return 0.5

    start = _parse_leave_dt(leave.get("start_date_time"))
    end = _parse_leave_dt(leave.get("end_date_time"))
    if not start or not end:
        return 0.0

    # Bound to month
    bounded_start = max(start, range_start)
    bounded_end = min(end, range_end)
    if bounded_start > bounded_end:
        return 0.0

    if duration == "full_day":
        # Night-shift single day stored across midnight → 1 day
        hours = (end - start).total_seconds() / 3600.0
        start_day = start.replace(hour=0, minute=0, second=0, microsecond=0)
        end_day = end.replace(hour=0, minute=0, second=0, microsecond=0)
        calendar_span = (end_day - start_day).days + 1
        if calendar_span == 2 and 0 < hours <= 24:
            return 1.0

    # Count calendar days overlapping the month (HRMS full-day / multi-day span).
    from datetime import timedelta

    day_count = 0
    cur = bounded_start.replace(hour=0, minute=0, second=0, microsecond=0)
    last = bounded_end.replace(hour=0, minute=0, second=0, microsecond=0)
    while cur <= last:
        day_count += 1
        cur += timedelta(days=1)
    return float(day_count)


def summarize_leaves(
    leaves: list[dict[str, Any]],
    *,
    start_date: str,
    end_date: str,
    only_approved: bool = True,
) -> dict[str, Any]:
    range_start = datetime.strptime(start_date, "%Y-%m-%d")
    range_end = datetime.strptime(end_date, "%Y-%m-%d").replace(
        hour=23, minute=59, second=59
    )

    leave_days = 0.0
    full_day_units = 0.0
    leave_hours = 0.0
    day_items: list[dict[str, Any]] = []
    hour_items: list[dict[str, Any]] = []

    for leave in leaves:
        status = str(leave.get("leave_status") or "").strip().lower()
        if only_approved and status != "approved":
            continue
        if status in ("rejected", "cancelled"):
            continue

        if _is_hourly(leave):
            hours = _hourly_hours(leave)
            leave_hours += hours
            hour_items.append(
                {
                    "id": str(leave.get("_id") or ""),
                    "hours": hours,
                    "status": status,
                    "start_date_time": leave.get("start_date_time"),
                    "end_date_time": leave.get("end_date_time"),
                }
            )
        else:
            duration = str(leave.get("leaveTimeDuration") or "full_day").strip().lower()
            units = _day_units(leave, range_start, range_end)
            leave_days += units
            # Half-days never count toward the free full-day allowance
            if duration not in ("first_half", "second_half"):
                full_day_units += units
            day_items.append(
                {
                    "id": str(leave.get("_id") or ""),
                    "days": units,
                    "duration": leave.get("leaveTimeDuration"),
                    "status": status,
                    "start_date_time": leave.get("start_date_time"),
                    "end_date_time": leave.get("end_date_time"),
                }
            )

    return {
        "leave_days": round(leave_days, 2),
        "full_day_units": round(full_day_units, 2),
        "leave_hours": round(leave_hours, 2),
        "day_items": day_items,
        "hour_items": hour_items,
    }


def apply_free_full_leave_day(
    leave_days: float,
    *,
    full_day_units: float = 0.0,
) -> float:
    """Company rule: first 1.0 *full-day* leave is free on the sheet.

    - Free −1 only when there is at least one full_day unit (not half-days)
    - Half-days alone (e.g. 0.5+0.5+0.5 = 1.5) stay as-is — no free day
    - Leave Hours / OT are not affected (caller must not pass those here)
    """
    try:
        days = float(leave_days or 0)
        full = float(full_day_units or 0)
    except (TypeError, ValueError):
        return 0.0
    if full >= 1:
        return round(days - 1.0, 2)
    return round(days, 2)


def is_intern_position(position: str | None) -> bool:
    return str(position or "").strip().lower() == "intern"


def apply_intern_hourly_free(
    hour_items: list[dict[str, Any]],
    *,
    max_free_events: int = 2,
    max_free_hours_per_event: float = 2.0,
) -> float:
    """Intern Leave(Hours): up to 2 free hourly events, each only if hours <= 2.

    - Event hours <= 2 and free slot left → fully free (does not charge); consumes 1 slot
    - Event hours > 2 → fully charged; does NOT consume a free slot
    - Event hours <= 2 but no slots left → fully charged
    Events are processed in start_date_time order.
    """
    def _sort_key(item: dict[str, Any]) -> datetime:
        return _parse_leave_dt(item.get("start_date_time")) or datetime.min

    charged = 0.0
    free_left = max_free_events
    for item in sorted(hour_items, key=_sort_key):
        try:
            hours = float(item.get("hours") or 0)
        except (TypeError, ValueError):
            hours = 0.0
        if hours <= 0:
            continue
        if hours <= max_free_hours_per_event and free_left > 0:
            free_left -= 1
            continue
        charged += hours
    return round(charged, 2)


def apply_position_leave_sheet(
    *,
    position: str | None,
    leave_days: float,
    full_day_units: float,
    leave_hours: float,
    hour_items: list[dict[str, Any]],
) -> dict[str, Any]:
    """Sheet Leave(Days)/Leave(Hours) by Position (Employee vs Intern)."""
    if is_intern_position(position):
        # Intern: no free full day; hourly free rule only
        return {
            "position": "Intern",
            "leave_days": round(float(leave_days or 0), 2),
            "leave_hours": apply_intern_hourly_free(hour_items),
        }

    # Employee / default: existing full-day free rule; hours unchanged
    return {
        "position": str(position or "").strip() or "Employee",
        "leave_days": apply_free_full_leave_day(
            leave_days,
            full_day_units=full_day_units,
        ),
        "leave_hours": round(float(leave_hours or 0), 2),
    }


def calc_overtime_hours(date_value: Any, start_time: Any, end_time: Any) -> float:
    """Match HRMS attendance analytics OT rounding."""
    date_str = None
    if isinstance(date_value, str) and date_value.strip():
        for fmt in ("%Y-%m-%d", "%d-%m-%Y"):
            try:
                date_str = datetime.strptime(date_value.strip()[:10], fmt).strftime("%Y-%m-%d")
                break
            except ValueError:
                continue
    if not date_str:
        return 0.0

    try:
        start = datetime.strptime(f"{date_str} {str(start_time).strip()}", "%Y-%m-%d %H:%M")
        end = datetime.strptime(f"{date_str} {str(end_time).strip()}", "%Y-%m-%d %H:%M")
    except ValueError:
        return 0.0

    if end <= start:
        from datetime import timedelta

        end = end + timedelta(days=1)
    if end <= start:
        return 0.0

    minutes = int((end - start).total_seconds() // 60)
    full_hours = minutes // 60
    remaining = minutes % 60
    extra = 0.0
    if remaining > 15:
        extra = 0.5 if remaining <= 45 else 1.0
    return float(full_hours) + extra


def summarize_overtime(
    overtimes: list[dict[str, Any]],
    *,
    only_approved: bool = True,
) -> dict[str, Any]:
    total = 0.0
    items: list[dict[str, Any]] = []
    for ot in overtimes:
        status = str(ot.get("overtime_status") or "").strip().lower()
        if only_approved and status != "approved":
            continue
        if status == "rejected":
            continue
        hours = calc_overtime_hours(ot.get("date"), ot.get("start_time"), ot.get("end_time"))
        total += hours
        items.append(
            {
                "id": str(ot.get("_id") or ""),
                "date": ot.get("date"),
                "hours": hours,
                "status": status,
            }
        )
    return {"ot_hours": round(total, 2), "items": items}
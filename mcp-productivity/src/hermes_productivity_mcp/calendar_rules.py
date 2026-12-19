"""Calendar helpers for productivity month tabs."""

from __future__ import annotations

import calendar
from datetime import date

MONTH_NAMES = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


def month_name(month: int) -> str:
    if month < 1 or month > 12:
        raise ValueError(f"month must be 1-12, got {month}")
    return MONTH_NAMES[month - 1]


def previous_year_month(year: int, month: int) -> tuple[int, int]:
    if month < 1 or month > 12:
        raise ValueError(f"month must be 1-12, got {month}")
    if month == 1:
        return year - 1, 12
    return year, month - 1


def days_in_month(year: int, month: int) -> int:
    return calendar.monthrange(year, month)[1]


def is_weekend(year: int, month: int, day: int) -> bool:
    """Saturday/Sunday are non-working days for productivity sheets."""
    return date(year, month, day).weekday() >= 5


def weekend_days(year: int, month: int) -> list[int]:
    last = days_in_month(year, month)
    return [day for day in range(1, last + 1) if is_weekend(year, month, day)]

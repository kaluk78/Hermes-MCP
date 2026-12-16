"""C1 working-days: weekdays + 0.5 for the last Saturday only."""

from __future__ import annotations

import calendar
from datetime import date


def calculate_c1_working_days(year: int, month: int) -> float:
    """Return Working days for salary sheet cell C1.

    - Mon–Fri: +1 each
    - Only the last Saturday of the month: +0.5
    - Other Saturdays / Sundays: 0
    """
    if not (1 <= month <= 12):
        raise ValueError(f"Invalid month: {month}")
    if year < 1970 or year > 2100:
        raise ValueError(f"Invalid year: {year}")

    days_in_month = calendar.monthrange(year, month)[1]
    weekdays = 0
    last_saturday: date | None = None

    for day in range(1, days_in_month + 1):
        d = date(year, month, day)
        wd = d.weekday()  # Mon=0 … Sun=6
        if wd <= 4:
            weekdays += 1
        elif wd == 5:
            last_saturday = d

    return float(weekdays) + (0.5 if last_saturday else 0.0)


def month_date_range(year: int, month: int) -> tuple[str, str]:
    """Inclusive YYYY-MM-DD start/end for the calendar month."""
    days_in_month = calendar.monthrange(year, month)[1]
    return f"{year:04d}-{month:02d}-01", f"{year:04d}-{month:02d}-{days_in_month:02d}"
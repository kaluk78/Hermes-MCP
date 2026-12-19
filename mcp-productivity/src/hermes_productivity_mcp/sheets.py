"""Productivity workbook helpers: duplicate previous month tab and reset calendar."""

from __future__ import annotations

import os
import re
from typing import Any

from .calendar_rules import (
    days_in_month,
    is_weekend,
    month_name,
    previous_year_month,
)


class ProductivitySheetsError(RuntimeError):
    pass


def _sheet_registry() -> dict[str, dict[str, str]]:
    """Return configured productivity workbooks keyed by short name.

    PRODUCTIVITY_SHEETS format:
      javascript:<id>,python:<id>
    PRODUCTIVITY_SPREADSHEET_ID remains a fallback for the original JS workbook.
    """
    registry: dict[str, dict[str, str]] = {}
    raw = (os.getenv("PRODUCTIVITY_SHEETS") or "").strip()
    if raw:
        for part in raw.split(","):
            item = part.strip()
            if not item:
                continue
            if ":" not in item:
                raise ProductivitySheetsError(
                    "PRODUCTIVITY_SHEETS entries must look like name:spreadsheet_id"
                )
            key, _, sid = item.partition(":")
            key = key.strip().lower()
            sid = sid.strip()
            if not key or not sid:
                raise ProductivitySheetsError(
                    "PRODUCTIVITY_SHEETS entries must look like name:spreadsheet_id"
                )
            registry[key] = {
                "key": key,
                "spreadsheet_id": sid,
                "title": {
                    "javascript": "Javascript Productivity - 2027",
                    "python": "Python Productivity - 2027",
                }.get(key, key),
            }
    fallback = (os.getenv("PRODUCTIVITY_SPREADSHEET_ID") or "").strip()
    if fallback and "javascript" not in registry:
        registry["javascript"] = {
            "key": "javascript",
            "spreadsheet_id": fallback,
            "title": "Javascript Productivity - 2027",
        }
    if not registry:
        raise ProductivitySheetsError(
            "No productivity sheets configured. Set PRODUCTIVITY_SHEETS in mcp-productivity/.env."
        )
    return registry


def list_configured_sheets() -> dict[str, Any]:
    sheets = list(_sheet_registry().values())
    return {"sheets": sheets}


def resolve_sheet(sheet: str | None) -> dict[str, str]:
    registry = _sheet_registry()
    raw = (sheet or "").strip().lower()
    if not raw:
        names = ", ".join(sorted(registry))
        raise ProductivitySheetsError(
            "Sheet name is required when multiple productivity sheets are configured. "
            f"Use one of: {names}."
        )

    aliases = {
        "javascript": "javascript",
        "js": "javascript",
        "javascript productivity": "javascript",
        "javascript productivity - 2027": "javascript",
        "python": "python",
        "python productivity": "python",
        "python productivity - 2027": "python",
    }
    key = aliases.get(raw, raw)
    if key not in registry:
        # Allow matching against configured titles.
        for item in registry.values():
            if raw == item["title"].lower() or raw == item["key"]:
                return item
        names = ", ".join(sorted(registry))
        raise ProductivitySheetsError(
            f"Unknown productivity sheet '{sheet}'. Use one of: {names}."
        )
    return registry[key]


def _spreadsheet_id(sheet: str | None = None) -> str:
    return resolve_sheet(sheet)["spreadsheet_id"]


def _sa_file() -> str:
    path = (os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE") or "").strip()
    if not path:
        raise ProductivitySheetsError(
            "GOOGLE_SERVICE_ACCOUNT_FILE is not set. "
            "Share the productivity sheet with the service account as Editor."
        )
    if not os.path.isfile(path):
        raise ProductivitySheetsError(f"Service account file not found: {path}")
    return path


def _open_spreadsheet(sheet: str | None = None):
    try:
        import gspread
        from google.oauth2.service_account import Credentials
    except ImportError as exc:
        raise ProductivitySheetsError("gspread/google-auth not installed") from exc

    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]
    creds = Credentials.from_service_account_file(_sa_file(), scopes=scopes)
    gc = gspread.authorize(creds)
    try:
        return gc.open_by_key(_spreadsheet_id(sheet))
    except Exception as exc:  # noqa: BLE001
        raise ProductivitySheetsError(
            f"Cannot open productivity spreadsheet: {exc}. "
            "Share the sheet with the service account email as Editor."
        ) from exc


def _tab_map(spreadsheet) -> dict[str, Any]:
    return {ws.title: ws for ws in spreadsheet.worksheets()}


def list_month_tabs(sheet: str) -> dict[str, Any]:
    resolved = resolve_sheet(sheet)
    sh = _open_spreadsheet(sheet)
    tabs = [
        {"title": ws.title, "index": ws.index, "sheet_id": ws.id}
        for ws in sh.worksheets()
    ]
    return {
        "sheet": resolved["key"],
        "spreadsheet_id": resolved["spreadsheet_id"],
        "title": sh.title,
        "tabs": tabs,
    }


def _cell(row: list[str], idx: int = 0) -> str:
    if idx >= len(row):
        return ""
    return str(row[idx] or "").strip()


def _parse_day(value: str) -> int | None:
    raw = str(value or "").strip()
    if not raw.isdigit():
        return None
    day = int(raw)
    if 1 <= day <= 31:
        return day
    return None


def detect_layout(values: list[list[str]]) -> dict[str, int]:
    """Find first day row, last contiguous day row, and Total row (1-based).

    Productivity tabs keep blank header/spacer rows. Example January 2027:
    rows 1-4 header/blank, days 1-31 on rows 5-35, blank row 36, Total on 37.
    """
    first_day_row = None
    total_row = None
    for idx, row in enumerate(values, start=1):
        label = _cell(row, 0)
        if first_day_row is None and _parse_day(label) == 1:
            first_day_row = idx
        if label.lower() == "total":
            total_row = idx
            break
    if first_day_row is None:
        raise ProductivitySheetsError(
            "Could not find day 1 in column A. Header/layout may be different."
        )
    if total_row is None:
        raise ProductivitySheetsError(
            "Could not find Total row in column A. Refusing to edit this tab."
        )
    if total_row <= first_day_row:
        raise ProductivitySheetsError("Total row is above day rows; layout is invalid.")

    last_day_row = first_day_row
    expected = 1
    for idx in range(first_day_row, total_row):
        day = _parse_day(_cell(values[idx - 1], 0) if idx - 1 < len(values) else "")
        if day != expected:
            break
        last_day_row = idx
        expected += 1
    day_count = last_day_row - first_day_row + 1
    if day_count < 28:
        raise ProductivitySheetsError(
            f"Found only {day_count} contiguous day rows; layout looks incomplete."
        )
    return {
        "first_day_row": first_day_row,
        "last_day_row": last_day_row,
        "total_row": total_row,
        "day_count": day_count,
        "header_rows": first_day_row - 1,
    }


def _last_used_col(values: list[list[str]], layout: dict[str, int]) -> int:
    last = 1
    scan_until = min(len(values), layout["total_row"])
    for row in values[:scan_until]:
        for idx, cell in enumerate(row, start=1):
            if str(cell or "").strip():
                last = max(last, idx)
    # Keep a little room so green/red blocks and trailing employee columns stay covered.
    return max(last, 15)


def _col_letter(n: int) -> str:
    letters = ""
    while n:
        n, rem = divmod(n - 1, 26)
        letters = chr(65 + rem) + letters
    return letters


def _find_template_rows(
    *,
    year: int,
    month: int,
    first_day_row: int,
    day_count: int,
) -> tuple[int, int]:
    weekday_row = None
    weekend_row = None
    for day in range(1, day_count + 1):
        row = first_day_row + day - 1
        if is_weekend(year, month, day):
            if weekend_row is None:
                weekend_row = row
        elif weekday_row is None:
            weekday_row = row
        if weekday_row and weekend_row:
            break
    if weekday_row is None or weekend_row is None:
        raise ProductivitySheetsError(
            "Could not find both a weekday row and a weekend row to copy formatting from."
        )
    return weekday_row, weekend_row


def _copy_row_format(
    spreadsheet,
    *,
    sheet_id: int,
    source_row: int,
    dest_row: int,
    last_col: int,
) -> None:
    spreadsheet.batch_update(
        {
            "requests": [
                {
                    "copyPaste": {
                        "source": {
                            "sheetId": sheet_id,
                            "startRowIndex": source_row - 1,
                            "endRowIndex": source_row,
                            "startColumnIndex": 0,
                            "endColumnIndex": last_col,
                        },
                        "destination": {
                            "sheetId": sheet_id,
                            "startRowIndex": dest_row - 1,
                            "endRowIndex": dest_row,
                            "startColumnIndex": 0,
                            "endColumnIndex": last_col,
                        },
                        "pasteType": "PASTE_FORMAT",
                        "pasteOrientation": "NORMAL",
                    }
                }
            ]
        }
    )


_RANGE_RE = re.compile(r"(\$?[A-Z]{1,3}\$?)(\d+):(\$?[A-Z]{1,3}\$?)(\d+)")


def retarget_total_formula(formula: str, *, first_day_row: int, last_day_row: int) -> str:
    """Keep Total formula logic; point day ranges at the new month's first/last day rows."""
    text = str(formula or "")
    if not text.startswith("="):
        return text

    def _replace(match: re.Match[str]) -> str:
        start_row = int(match.group(2))
        if start_row != first_day_row:
            return match.group(0)
        return f"{match.group(1)}{first_day_row}:{match.group(3)}{last_day_row}"

    return _RANGE_RE.sub(_replace, text)


def _retarget_total_formulas(ws, layout: dict[str, int]) -> None:
    """After day rows are added/removed, Total must sum the new month's day span."""
    first_day_row = layout["first_day_row"]
    last_day_row = layout["last_day_row"]
    total_row = layout["total_row"]
    last_col = max(int(getattr(ws, "col_count", 0) or 0), 36)
    end_letter = _col_letter(last_col)
    raw = ws.get(
        f"A{total_row}:{end_letter}{total_row}",
        value_render_option="FORMULA",
    )
    current = list(raw[0]) if raw else []
    if not current:
        raise ProductivitySheetsError("Total row formulas could not be read.")

    updated = [
        retarget_total_formula(
            cell,
            first_day_row=first_day_row,
            last_day_row=last_day_row,
        )
        for cell in current
    ]
    if updated == [str(cell or "") for cell in current]:
        return
    ws.update(
        [updated],
        range_name=f"A{total_row}:{_col_letter(len(updated))}{total_row}",
        value_input_option="USER_ENTERED",
    )


def _adjust_day_rows(ws, layout: dict[str, int], needed_days: int) -> dict[str, int]:
    current = layout["day_count"]
    if needed_days == current:
        return layout
    if needed_days > current:
        # Insert missing day rows after the last day, before spacer/Total.
        ws.insert_rows(
            [[""] for _ in range(needed_days - current)],
            row=layout["last_day_row"] + 1,
            inherit_from_before=True,
        )
    else:
        # Delete extra trailing day rows only (e.g. Jan 31 → Feb 28).
        start = layout["first_day_row"] + needed_days
        end = layout["last_day_row"]
        ws.delete_rows(start, end)
    values = ws.get_all_values()
    return detect_layout(values)


def create_month_worksheet(*, year: int, month: int, sheet: str) -> dict[str, Any]:
    """Duplicate previous month tab, clear data, apply new-month calendar."""
    if month < 1 or month > 12:
        raise ProductivitySheetsError("month must be 1-12")
    if year < 2000 or year > 2100:
        raise ProductivitySheetsError("year looks invalid")

    target_name = month_name(month)
    prev_year, prev_month = previous_year_month(year, month)
    source_name = month_name(prev_month)

    # New year January is created manually (stakeholder rule).
    if month == 1:
        raise ProductivitySheetsError(
            "January must be created manually in the new yearly workbook. "
            "Automation starts from February by duplicating January."
        )

    resolved = resolve_sheet(sheet)
    sh = _open_spreadsheet(sheet)
    tabs = _tab_map(sh)
    if target_name in tabs:
        raise ProductivitySheetsError(
            f"Tab '{target_name}' already exists. Refusing to overwrite."
        )
    if source_name not in tabs:
        raise ProductivitySheetsError(
            f"Previous month tab '{source_name}' not found. "
            f"Create {source_name} {prev_year} first."
        )

    source = tabs[source_name]
    source_values = source.get_all_values()
    source_layout = detect_layout(source_values)
    expected_prev_days = days_in_month(prev_year, prev_month)
    if source_layout["day_count"] != expected_prev_days:
        raise ProductivitySheetsError(
            f"Tab '{source_name}' has {source_layout['day_count']} day rows, "
            f"expected {expected_prev_days} for {source_name} {prev_year}."
        )

    weekday_row, weekend_row = _find_template_rows(
        year=prev_year,
        month=prev_month,
        first_day_row=source_layout["first_day_row"],
        day_count=source_layout["day_count"],
    )
    last_col = _last_used_col(source_values, source_layout)

    # Insert duplicate at far left, already named as the new month.
    new_ws = sh.duplicate_sheet(
        source.id,
        insert_sheet_index=0,
        new_sheet_name=target_name,
    )

    layout = detect_layout(new_ws.get_all_values())
    needed = days_in_month(year, month)
    layout = _adjust_day_rows(new_ws, layout, needed)

    first_day_row = layout["first_day_row"]
    # Keep format donors on scratch rows below Total so restyling day rows
    # cannot overwrite the weekday/weekend templates mid-loop.
    src_weekday_day = weekday_row - source_layout["first_day_row"] + 1
    src_weekend_day = weekend_row - source_layout["first_day_row"] + 1
    if src_weekday_day <= layout["day_count"]:
        weekday_row = first_day_row + src_weekday_day - 1
    else:
        weekday_row = first_day_row
    if src_weekend_day <= layout["day_count"]:
        weekend_row = first_day_row + src_weekend_day - 1
    else:
        weekend_row = first_day_row + 1

    scratch_weekday_row = layout["total_row"] + 2
    scratch_weekend_row = layout["total_row"] + 3
    _copy_row_format(
        sh,
        sheet_id=new_ws.id,
        source_row=weekday_row,
        dest_row=scratch_weekday_row,
        last_col=last_col,
    )
    _copy_row_format(
        sh,
        sheet_id=new_ws.id,
        source_row=weekend_row,
        dest_row=scratch_weekend_row,
        last_col=last_col,
    )
    weekday_row = scratch_weekday_row
    weekend_row = scratch_weekend_row

    # Write calendar dates and clear monthly data. Keep header + Total untouched.
    date_values = [[day] for day in range(1, needed + 1)]
    new_ws.update(
        date_values,
        range_name=f"A{first_day_row}:A{first_day_row + needed - 1}",
        value_input_option="USER_ENTERED",
    )
    last_letter = _col_letter(last_col)
    clear_range = (
        f"B{first_day_row}:{last_letter}{first_day_row + needed - 1}"
    )
    new_ws.batch_clear([clear_range])

    # Apply weekday / weekend formatting from template rows.
    # Copy format after clear so fills/borders match the productivity template.
    applied_weekends: list[int] = []
    applied_weekdays: list[int] = []
    for day in range(1, needed + 1):
        dest = first_day_row + day - 1
        if is_weekend(year, month, day):
            _copy_row_format(
                sh,
                sheet_id=new_ws.id,
                source_row=weekend_row,
                dest_row=dest,
                last_col=last_col,
            )
            applied_weekends.append(day)
        else:
            _copy_row_format(
                sh,
                sheet_id=new_ws.id,
                source_row=weekday_row,
                dest_row=dest,
                last_col=last_col,
            )
            applied_weekdays.append(day)

    # Re-write dates: PASTE_FORMAT does not change values, but keep A explicit.
    new_ws.update(
        date_values,
        range_name=f"A{first_day_row}:A{first_day_row + needed - 1}",
        value_input_option="USER_ENTERED",
    )

    # Remove scratch format rows so the sheet ends at Total.
    new_ws.delete_rows(scratch_weekday_row, scratch_weekend_row)

    final_values = new_ws.get_all_values()
    final_layout = detect_layout(final_values)
    # Inserting day rows does not expand Total SUM ranges; retarget them to this month.
    _retarget_total_formulas(new_ws, final_layout)
    total_label = _cell(final_values[final_layout["total_row"] - 1], 0)
    tabs_after = [ws.title for ws in sh.worksheets()]

    # Safety: source month tab must still exist and stay unchanged by this flow.
    if source_name not in tabs_after:
        raise ProductivitySheetsError(
            f"Source tab '{source_name}' disappeared after create; abort state unexpected."
        )

    return {
        "sheet": resolved["key"],
        "spreadsheet_id": resolved["spreadsheet_id"],
        "workbook": sh.title,
        "created_tab": target_name,
        "source_tab": source_name,
        "year": year,
        "month": month,
        "days": needed,
        "weekend_days": applied_weekends,
        "weekday_days": applied_weekdays,
        "first_day_row": final_layout["first_day_row"],
        "total_row": final_layout["total_row"],
        "total_label": total_label,
        "cleared_range": clear_range,
        "tabs_left_to_right": tabs_after,
        "message": (
            f"Created {target_name} from {source_name}; data cleared; "
            f"header and Total kept; calendar days={needed}; "
            f"weekend strips applied."
        ),
    }

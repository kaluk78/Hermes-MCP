"""Google Sheet helpers for salary Main tab (C1, E, F, R only)."""

from __future__ import annotations

import csv
import io
import os
import re
from typing import Any

import httpx

HEADER_ROW = 5  # 1-based
DATA_START_ROW = 6

COL_EMP_ID = 1  # A
COL_NAME = 2  # B
COL_POSITION = 4  # D
COL_LEAVE_DAYS = 5  # E
COL_LEAVE_HOURS = 6  # F
COL_OT_HOURS = 18  # R
CELL_WORKING_DAYS = "C1"


def _normalize_emp_id(value: str | int | None) -> str:
    """Pad numeric Emp ID to 3 digits so sheet `7` matches HRMS `007`."""
    raw = str(value or "").strip()
    if not raw:
        return ""
    if raw.isdigit():
        return raw.zfill(3)
    return raw


class SheetsError(RuntimeError):
    pass


def _spreadsheet_id() -> str:
    return (
        os.getenv("GOOGLE_SHEETS_SPREADSHEET_ID")
        or "1Bm9-vRVnc8anVUS-xgg4SRP5KHb2PDTnDIMr7P6Ql7M"
    ).strip()


def _worksheet_name() -> str:
    return (os.getenv("GOOGLE_SHEETS_WORKSHEET_NAME") or "Main").strip()


def _employees_from_rows(rows: list[list[Any]]) -> list[dict[str, Any]]:
    """Parse Emp ID + Name from sheet value rows (0-based list index)."""
    employees: list[dict[str, Any]] = []
    for idx in range(DATA_START_ROW - 1, len(rows)):
        row = rows[idx]
        if len(row) < 2:
            continue
        emp_id = _normalize_emp_id(
            row[COL_EMP_ID - 1] if len(row) >= COL_EMP_ID else ""
        )
        name = str(row[COL_NAME - 1] if len(row) >= COL_NAME else "").strip()
        position = (
            str(row[COL_POSITION - 1]).strip()
            if len(row) >= COL_POSITION
            else ""
        )
        if not emp_id:
            continue
        if not re.match(r"^\d+$", emp_id) and not emp_id:
            continue
        employees.append(
            {
                "sheet_row": idx + 1,
                "emp_logical_id": emp_id,
                "name": name,
                "position": position,
            }
        )
    return employees


def read_sheet_employees_via_export() -> list[dict[str, Any]]:
    """Read Emp ID + Name using public CSV export (Anyone-with-link)."""
    sid = _spreadsheet_id()
    url = f"https://docs.google.com/spreadsheets/d/{sid}/export?format=csv"
    try:
        with httpx.Client(timeout=60.0, follow_redirects=True) as client:
            resp = client.get(url)
    except httpx.HTTPError as exc:
        raise SheetsError(f"Failed to export sheet CSV: {exc}") from exc
    if resp.status_code >= 400:
        raise SheetsError(
            f"Sheet export failed ({resp.status_code}). "
            "Share sheet Anyone-with-link, or set GOOGLE_SERVICE_ACCOUNT_FILE "
            "with Editor access (preferred for Restricted sheets)."
        )

    reader = csv.reader(io.StringIO(resp.text))
    return _employees_from_rows(list(reader))


def _open_worksheet():
    sa_file = (os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE") or "").strip()
    if not sa_file:
        raise SheetsError(
            "GOOGLE_SERVICE_ACCOUNT_FILE is not set. "
            "Create a Google service account, download JSON, share the sheet "
            "with the SA email as Editor, then set the env var."
        )
    if not os.path.isfile(sa_file):
        raise SheetsError(f"Service account file not found: {sa_file}")

    try:
        import gspread
        from google.oauth2.service_account import Credentials
    except ImportError as exc:
        raise SheetsError("gspread/google-auth not installed") from exc

    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]
    creds = Credentials.from_service_account_file(sa_file, scopes=scopes)
    gc = gspread.authorize(creds)
    sh = gc.open_by_key(_spreadsheet_id())
    return sh.worksheet(_worksheet_name())


def read_sheet_employees_via_sa() -> list[dict[str, Any]]:
    """Read Emp ID + Name via service account (works on Restricted sheets)."""
    ws = _open_worksheet()
    return _employees_from_rows(ws.get_all_values())


def list_sheet_employees() -> list[dict[str, Any]]:
    """Prefer SA read; fall back to public CSV export if SA is unavailable."""
    sa_file = (os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE") or "").strip()
    if sa_file and os.path.isfile(sa_file):
        return read_sheet_employees_via_sa()
    return read_sheet_employees_via_export()


def fill_salary_inputs(
    *,
    working_days_c1: float,
    employee_inputs: list[dict[str, Any]],
) -> dict[str, Any]:
    """Clear+write C1 and per-employee E/F/R. Leaves other columns untouched.

    employee_inputs items need: emp_logical_id, name, leave_days, leave_hours, ot_hours
    Optional sheet_row if already known.
    """
    ws = _open_worksheet()

    # Build map from sheet
    all_values = ws.get_all_values()
    sheet_rows: list[dict[str, Any]] = []
    for idx in range(DATA_START_ROW - 1, len(all_values)):
        row = all_values[idx]
        if len(row) < 2:
            continue
        emp_id = _normalize_emp_id(
            row[COL_EMP_ID - 1] if len(row) >= COL_EMP_ID else ""
        )
        name = str(row[COL_NAME - 1]).strip() if len(row) >= COL_NAME else ""
        if not emp_id:
            continue
        sheet_rows.append({"sheet_row": idx + 1, "emp_logical_id": emp_id, "name": name})

    by_id = {r["emp_logical_id"]: r for r in sheet_rows}
    updates: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []

    # C1 working days
    ws.update_acell(CELL_WORKING_DAYS, working_days_c1)
    updates.append({"cell": CELL_WORKING_DAYS, "value": working_days_c1})

    for item in employee_inputs:
        emp_id = _normalize_emp_id(item.get("emp_logical_id"))
        name = str(item.get("name") or "").strip()
        sheet_row = item.get("sheet_row")
        row_meta = by_id.get(emp_id)
        if not row_meta:
            skipped.append({"emp_logical_id": emp_id, "reason": "not_in_sheet"})
            continue
        if name and row_meta["name"].lower() != name.lower():
            skipped.append(
                {
                    "emp_logical_id": emp_id,
                    "reason": "name_mismatch",
                    "sheet_name": row_meta["name"],
                    "input_name": name,
                }
            )
            continue
        r = int(sheet_row or row_meta["sheet_row"])
        leave_days = item.get("leave_days", 0) or 0
        leave_hours = item.get("leave_hours", 0) or 0
        ot_hours = item.get("ot_hours", 0) or 0

        # Clear + fill only E, F, R
        ws.update_cell(r, COL_LEAVE_DAYS, leave_days)
        ws.update_cell(r, COL_LEAVE_HOURS, leave_hours)
        ws.update_cell(r, COL_OT_HOURS, ot_hours)
        updates.append(
            {
                "sheet_row": r,
                "emp_logical_id": emp_id,
                "name": row_meta["name"],
                "D_leave_days": leave_days,
                "E_leave_hours": leave_hours,
                "Q_ot_hours": ot_hours,
            }
        )

    return {
        "spreadsheet_id": _spreadsheet_id(),
        "worksheet": _worksheet_name(),
        "working_days_c1": working_days_c1,
        "updated": updates,
        "skipped": skipped,
    }
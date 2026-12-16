"""stdio MCP server: dedicated Hermes HRMS salary tools."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from .hrms_client import HrmsClient, HrmsError
from .sheets import SheetsError, fill_salary_inputs, list_sheet_employees
from .working_days import calculate_c1_working_days, month_date_range

mcp = FastMCP(
    "hermes-hrms",
    instructions=(
        "Dedicated MCP for company salary Google Sheet fill. "
        "Use these tools to compute C1 working days, pull Leave Days / Leave Hours / OT "
        "from HRMS, and write only yellow input cells C1/D/E/Q. "
        "Do not modify Tax, Hold, Other Ded., formulas, or Basic salary."
    ),
)


def _load_dotenv_if_present() -> None:
    """Minimal .env loader (no python-dotenv dependency)."""
    root = Path(__file__).resolve().parents[2]
    env_path = root / ".env"
    if not env_path.is_file():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv_if_present()


def _ok(data: Any) -> str:
    return json.dumps(data, indent=2, default=str)


def _err(message: str, **extra: Any) -> str:
    payload = {"ok": False, "error": message, **extra}
    return json.dumps(payload, indent=2, default=str)


@mcp.tool()
def calculate_working_days(year: int, month: int) -> str:
    """Calculate salary sheet C1 Working days for a month.

    Logic: count Mon–Fri as 1 each, then add 0.5 only for the last Saturday
    of that month (fun Saturday). Other Saturdays and Sundays are 0.
    """
    try:
        value = calculate_c1_working_days(year, month)
        start, end = month_date_range(year, month)
        return _ok(
            {
                "ok": True,
                "year": year,
                "month": month,
                "working_days_c1": value,
                "start_date": start,
                "end_date": end,
                "rule": "weekdays + 0.5 last Saturday only",
            }
        )
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


@mcp.tool()
def list_salary_sheet_employees() -> str:
    """Read Emp ID + Name rows from the configured Google Sheet (Main tab).

    Prefers service account; falls back to public CSV export if SA is unset.
    """
    try:
        employees = list_sheet_employees()
        return _ok(
            {
                "ok": True,
                "count": len(employees),
                "employees": employees,
            }
        )
    except SheetsError as exc:
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


@mcp.tool()
def resolve_hrms_employee(emp_logical_id: str, name: str = "") -> str:
    """Resolve sheet Emp ID (+ optional Name) to HRMS employee / user ids.

    Matching: Emp ID (employeeIdLogical) is mandatory; Name is case-insensitive
    verification when provided.
    """
    try:
        client = HrmsClient()
        result = client.find_employee(
            emp_logical_id=emp_logical_id,
            name=name or None,
        )
        result["ok"] = bool(result.get("matched"))
        return _ok(result)
    except HrmsError as exc:
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


@mcp.tool()
def get_employee_salary_inputs(
    emp_logical_id: str,
    year: int,
    month: int,
    name: str = "",
) -> str:
    """Fetch one employee's Leave Days, Leave Hours, and OT Hours for a month from HRMS.

    - Leave Days: approved non-hourly leaves (full/half/multi)
    - Leave Hours: approved hourly leaves
    - OT Hours: approved overtime (HRMS rounding)
    """
    try:
        client = HrmsClient()
        result = client.get_employee_month_inputs(
            emp_logical_id=emp_logical_id,
            year=year,
            month=month,
            name=name or None,
        )
        return _ok(result)
    except HrmsError as exc:
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


@mcp.tool()
def get_month_salary_inputs(year: int, month: int) -> str:
    """Build full month payroll input bundle from the Google Sheet employee list + HRMS.

    Returns C1 working days and per-employee leave_days / leave_hours / ot_hours.
    Does not write the sheet.
    """
    try:
        employees = list_sheet_employees()
        client = HrmsClient()
        bundle = client.get_month_payroll_bundle(
            year=year,
            month=month,
            employees=employees,
        )
        bundle["ok"] = True
        return _ok(bundle)
    except (HrmsError, SheetsError) as exc:
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


@mcp.tool()
def fill_salary_sheet(year: int, month: int) -> str:
    """Run the salary sheet fill for a month: compute C1, pull HRMS inputs, write C1/D/E/Q.

    Clears/overwrites only Working days (C1), Leave Days (D), Leave Hours (E), OT Hours (Q).
    Requires GOOGLE_SERVICE_ACCOUNT_FILE with Editor access on the sheet.
    """
    try:
        employees = list_sheet_employees()
        client = HrmsClient()
        bundle = client.get_month_payroll_bundle(
            year=year,
            month=month,
            employees=employees,
        )
        write_rows = []
        for row in bundle["employees_ok"]:
            # Attach sheet_row from sheet list
            match = next(
                (
                    e
                    for e in employees
                    if e["emp_logical_id"] == row["emp_logical_id"]
                    and e["name"].lower() == str(row["name"]).lower()
                ),
                None,
            )
            write_rows.append(
                {
                    "emp_logical_id": row["emp_logical_id"],
                    "name": row["name"],
                    "sheet_row": match["sheet_row"] if match else None,
                    "leave_days": row["leave_days"],
                    "leave_hours": row["leave_hours"],
                    "ot_hours": row["ot_hours"],
                }
            )

        written = fill_salary_inputs(
            working_days_c1=bundle["working_days_c1"],
            employee_inputs=write_rows,
        )
        return _ok(
            {
                "ok": True,
                "year": year,
                "month": month,
                "working_days_c1": bundle["working_days_c1"],
                "hrms_mismatches": bundle["mismatches"],
                "sheet_result": written,
                "message": (
                    f"Salary sheet filled for {year}-{month:02d}. "
                    "Ready for human verification."
                ),
            }
        )
    except (HrmsError, SheetsError) as exc:
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
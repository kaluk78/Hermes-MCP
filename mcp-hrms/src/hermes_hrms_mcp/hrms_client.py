"""HTTP client for local / company HRMS APIs used by salary MCP."""

from __future__ import annotations

import os
from typing import Any

import httpx

from .leave_math import apply_position_leave_sheet, summarize_leaves, summarize_overtime
from .working_days import calculate_c1_working_days, month_date_range


class HrmsError(RuntimeError):
    pass


class HrmsClient:
    def __init__(
        self,
        base_url: str | None = None,
        token: str | None = None,
        only_approved: bool | None = None,
        timeout: float = 60.0,
    ) -> None:
        self.base_url = (base_url or os.getenv("HRMS_BASE_URL") or "http://localhost:5000").rstrip(
            "/"
        )
        self.token = (token or os.getenv("HRMS_ACCESS_TOKEN") or "").strip()
        self.integration_origin = (
            os.getenv("HRMS_INTEGRATION_ORIGIN") or ""
        ).strip()
        if only_approved is None:
            only_approved = os.getenv("HRMS_ONLY_APPROVED", "true").lower() not in (
                "0",
                "false",
                "no",
            )
        self.only_approved = only_approved
        self.timeout = timeout
        if not self.token:
            raise HrmsError("HRMS_ACCESS_TOKEN is missing")

    def _headers(self) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
        }
        # Required by HRMS when INTEGRATION_CORS_ORIGINS is set
        if self.integration_origin:
            headers["X-Integration-Origin"] = self.integration_origin
        return headers

    def _unwrap(self, payload: Any) -> Any:
        if not isinstance(payload, dict):
            return payload
        # Common HRMS shapes: { status, data, message } or { success, data }
        if "data" in payload:
            return payload["data"]
        return payload

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        url = f"{self.base_url}{path}"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.get(url, headers=self._headers(), params=params or {})
        except httpx.HTTPError as exc:
            raise HrmsError(f"HRMS request failed: {exc}") from exc

        if resp.status_code == 401:
            raise HrmsError(
                "HRMS integration token unauthorized/invalid — use permanent empty-payload JWT"
            )
        if resp.status_code >= 400:
            raise HrmsError(f"HRMS {resp.status_code}: {resp.text[:500]}")

        try:
            body = resp.json()
        except ValueError as exc:
            raise HrmsError("HRMS returned non-JSON response") from exc
        return self._unwrap(body)

    def list_employees(self) -> list[dict[str, Any]]:
        # Permanent-token integration API (same shape as legacy /api/employee/employee)
        data = self.get("/api/integration/employees")
        if isinstance(data, dict) and "employees" in data:
            employees = data["employees"]
        elif isinstance(data, list):
            employees = data
        else:
            employees = []
        return [e for e in employees if isinstance(e, dict)]

    @staticmethod
    def _full_name(emp: dict[str, Any]) -> str:
        first = str(emp.get("firstName") or "").strip()
        last = str(emp.get("lastName") or "").strip()
        return f"{first} {last}".strip()

    @staticmethod
    def _normalize_emp_id(value: str | int | None) -> str:
        """Pad numeric Emp ID to 3 digits so sheet `7` matches HRMS `007`."""
        raw = str(value or "").strip()
        if not raw:
            return ""
        if raw.isdigit():
            return raw.zfill(3)
        return raw

    @staticmethod
    def _logical_id(emp: dict[str, Any]) -> str:
        raw = emp.get("employeeIdLogical")
        if raw is None or raw == "":
            return ""
        return HrmsClient._normalize_emp_id(raw)

    @staticmethod
    def _user_id(emp: dict[str, Any]) -> str:
        user = emp.get("userId")
        if isinstance(user, dict):
            return str(user.get("_id") or user.get("id") or "").strip()
        if user:
            return str(user).strip()
        return ""

    def find_employee(
        self,
        *,
        emp_logical_id: str,
        name: str | None = None,
    ) -> dict[str, Any]:
        target_id = self._normalize_emp_id(emp_logical_id)
        target_name = (name or "").strip().lower()
        matches = []
        for emp in self.list_employees():
            logical = self._logical_id(emp)
            if logical != target_id:
                continue
            full = self._full_name(emp)
            if target_name and full.lower() != target_name:
                matches.append(
                    {
                        "error": "name_mismatch",
                        "emp_logical_id": logical,
                        "expected_name": name,
                        "hrms_name": full,
                        "employee_mongo_id": str(emp.get("_id") or ""),
                        "user_id": self._user_id(emp),
                    }
                )
                continue
            return {
                "emp_logical_id": logical,
                "name": full,
                "first_name": emp.get("firstName"),
                "last_name": emp.get("lastName"),
                "employee_mongo_id": str(emp.get("_id") or ""),
                "user_id": self._user_id(emp),
                "matched": True,
            }
        if matches:
            return matches[0]
        return {
            "matched": False,
            "emp_logical_id": target_id,
            "error": "employee_not_found",
        }

    def _extract_list(self, data: Any) -> list[dict[str, Any]]:
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict)]
        if isinstance(data, dict):
            for key in ("items", "leaves", "overtimes", "data"):
                if isinstance(data.get(key), list):
                    return [x for x in data[key] if isinstance(x, dict)]
        return []

    def get_leaves_for_user(self, user_id: str, start_date: str, end_date: str) -> list[dict[str, Any]]:
        # Permanent-token integration API (same shape as legacy /api/leave/:userId)
        data = self.get(
            f"/api/integration/leave/{user_id}",
            params={"start_date": start_date, "end_date": end_date},
        )
        return self._extract_list(data)

    def get_overtime_for_user(
        self, user_id: str, start_date: str, end_date: str
    ) -> list[dict[str, Any]]:
        # Permanent-token integration API (same shape as legacy /api/overtime/:userId)
        data = self.get(
            f"/api/integration/overtime/{user_id}",
            params={"start_date": start_date, "end_date": end_date},
        )
        return self._extract_list(data)

    def get_employee_month_inputs(
        self,
        *,
        emp_logical_id: str,
        year: int,
        month: int,
        name: str | None = None,
        position: str | None = None,
    ) -> dict[str, Any]:
        start_date, end_date = month_date_range(year, month)
        resolved = self.find_employee(emp_logical_id=emp_logical_id, name=name)
        if not resolved.get("matched"):
            return {
                "ok": False,
                "year": year,
                "month": month,
                "start_date": start_date,
                "end_date": end_date,
                **resolved,
                "position": position or "",
                "leave_days": 0,
                "leave_hours": 0,
                "ot_hours": 0,
            }

        user_id = resolved["user_id"]
        if not user_id:
            return {
                "ok": False,
                "error": "missing_user_id",
                **resolved,
                "position": position or "",
                "leave_days": 0,
                "leave_hours": 0,
                "ot_hours": 0,
            }

        leaves = self.get_leaves_for_user(user_id, start_date, end_date)
        ots = self.get_overtime_for_user(user_id, start_date, end_date)
        leave_summary = summarize_leaves(
            leaves,
            start_date=start_date,
            end_date=end_date,
            only_approved=self.only_approved,
        )
        ot_summary = summarize_overtime(ots, only_approved=self.only_approved)

        hrms_leave_days = leave_summary["leave_days"]
        full_day_units = leave_summary["full_day_units"]
        sheet_leave = apply_position_leave_sheet(
            position=position,
            leave_days=hrms_leave_days,
            full_day_units=full_day_units,
            leave_hours=leave_summary["leave_hours"],
            hour_items=leave_summary["hour_items"],
        )

        return {
            "ok": True,
            "year": year,
            "month": month,
            "start_date": start_date,
            "end_date": end_date,
            "emp_logical_id": resolved["emp_logical_id"],
            "name": resolved["name"],
            "position": sheet_leave["position"],
            "employee_mongo_id": resolved["employee_mongo_id"],
            "user_id": user_id,
            "hrms_leave_days": hrms_leave_days,
            "full_day_units": full_day_units,
            "hrms_leave_hours": leave_summary["leave_hours"],
            "leave_days": sheet_leave["leave_days"],
            "leave_hours": sheet_leave["leave_hours"],
            "ot_hours": ot_summary["ot_hours"],
            "leave_day_items": leave_summary["day_items"],
            "leave_hour_items": leave_summary["hour_items"],
            "ot_items": ot_summary["items"],
        }

    def get_month_payroll_bundle(
        self,
        *,
        year: int,
        month: int,
        employees: list[dict[str, str]],
    ) -> dict[str, Any]:
        """employees: [{emp_logical_id, name, position}] from the salary sheet."""
        c1 = calculate_c1_working_days(year, month)
        rows = []
        mismatches = []
        for row in employees:
            result = self.get_employee_month_inputs(
                emp_logical_id=str(row.get("emp_logical_id") or "").strip(),
                year=year,
                month=month,
                name=row.get("name"),
                position=row.get("position"),
            )
            if result.get("ok"):
                rows.append(result)
            else:
                mismatches.append(result)
        return {
            "year": year,
            "month": month,
            "working_days_c1": c1,
            "employees_ok": rows,
            "mismatches": mismatches,
        }
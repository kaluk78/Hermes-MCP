"""HTTP client for the HRMS integration people-events API."""

from __future__ import annotations

import os
from typing import Any

import httpx


class HrCalendarHrmsError(RuntimeError):
    pass


class HrCalendarHrmsClient:
    def __init__(
        self,
        base_url: str | None = None,
        token: str | None = None,
        timeout: float = 60.0,
    ) -> None:
        self.base_url = (base_url or os.getenv("HRMS_BASE_URL") or "http://localhost:5000").rstrip(
            "/"
        )
        self.token = (token or os.getenv("HRMS_ACCESS_TOKEN") or "").strip()
        self.integration_origin = (os.getenv("HRMS_INTEGRATION_ORIGIN") or "").strip()
        self.timeout = timeout
        if not self.token:
            raise HrCalendarHrmsError("HRMS_ACCESS_TOKEN is missing")

    def _headers(self) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
        }
        if self.integration_origin:
            headers["X-Integration-Origin"] = self.integration_origin
        return headers

    def _unwrap(self, payload: Any) -> Any:
        if not isinstance(payload, dict):
            return payload
        if "data" in payload:
            return payload["data"]
        return payload

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        url = f"{self.base_url}{path}"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.get(url, headers=self._headers(), params=params or {})
        except httpx.HTTPError as exc:
            raise HrCalendarHrmsError(f"HRMS request failed: {exc}") from exc

        if resp.status_code == 401:
            raise HrCalendarHrmsError(
                "HRMS integration token unauthorized/invalid — use permanent empty-payload JWT"
            )
        if resp.status_code >= 400:
            raise HrCalendarHrmsError(f"HRMS {resp.status_code}: {resp.text[:500]}")

        try:
            body = resp.json()
        except ValueError as exc:
            raise HrCalendarHrmsError("HRMS returned non-JSON response") from exc
        return self._unwrap(body)

    def list_people_events(
        self,
        month: int | None = None,
        year: int | None = None,
        date: str = "",
        event_type: str = "",
    ) -> dict[str, Any]:
        params: dict[str, Any] = {}
        if month is not None:
            params["month"] = month
        if year is not None:
            params["year"] = year
        day = (date or "").strip()
        if day:
            params["date"] = day
        kind = (event_type or "").strip()
        if kind:
            params["type"] = kind
        data = self.get("/api/integration/hr-calendar/people-events", params=params)
        if not isinstance(data, dict):
            raise HrCalendarHrmsError("HRMS people-events response is not an object")
        return data

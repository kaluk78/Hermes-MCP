---
name: eom-salary-fill
description: Fill the company salary Google Sheet yellow inputs from HRMS for a given month via the dedicated hermes-hrms MCP.
---

# Salary sheet fill (Hermes)

## When to use

User asks to run salary for a month, fill salary sheet, or salary calculation for `YYYY-MM`.

## Rules

1. Use **only** MCP tools from server `hermes-hrms` (prefixed `mcp_hermes-hrms_*` / `mcp_hermes_hrms_*`).
2. Match employees by **Emp ID mandatory** (numeric IDs padded to 3 digits, e.g. `7` ↔ `007`) + **Name case-insensitive**.
3. Write **only**: Working days `C1`, Leave Days `D`, Leave Hours `E`, OT Hours `Q`.
4. Leave by sheet **Position** (col D): **Employee** — first `1.0` free only if a **full_day** exists (half-days never trigger free); hours as-is. **Intern** — no free full day; up to **2** free hourly leaves/month only if each event is `<= 2` hours (`>2h` fully charged and does not use a free slot). OT unchanged.
5. Do **not** touch Tax, Hold, Other Ded., Leave Enc., Other Ear., Notes, Basic, formulas.
6. After success, reply in Slack that the sheet is ready for human verification (include year-month).

## Steps

1. Parse month/year from the user (or last calendar day cron → that month).
2. Prefer one-shot: `fill_salary_sheet(year, month)` if Google service account is configured.
3. If write is blocked (no service account), call `get_month_salary_inputs(year, month)` and report values; tell user SA setup is needed to write.
4. On HRMS 401, check `HRMS_ACCESS_TOKEN` is the permanent integration JWT (empty payload).

## Example triggers

- `run salary for 2026-11`
- `fill salary sheet November 2026`
- `salary calculation verification for 2026-12`
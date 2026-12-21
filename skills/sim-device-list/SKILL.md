---
name: sim-device-list
description: Read company mobile device and SIM records from HRMS. Supports full list and this-month due list. Does not recharge.
---

# Company SIM / mobile device list (Hermes)

## When to use

User asks to list, show, or fetch company SIM cards / mobile devices, for example:
- `list company SIM cards`
- `show company mobile devices`
- `SIMs that need recharge this month`
- `report SIM cards due this month`

## Rules

1. Use **only** MCP tools from server `hermes-sim` (`mcp_hermes-sim_*` / `mcp_hermes_sim_*`).
2. Do **not** use salary tools from `hermes-hrms`.
3. Do **not** use productivity month-sheet tools from `hermes-productivity`.
4. Do **not** edit salary or productivity Google Sheets.
5. This step is read-only. Show both dates from the tool. Do **not** rename them.
6. `recharge_date` is the **Recharge Date**: the date the SIM was last recharged. Never call it Recharge Due.
7. `due_date` is the **Due Date**: the plan last valid day returned by HRMS. Show it separately.
8. Do **not** recharge any SIM and do **not** update HRMS.
9. If the user asks to recharge, say recharge is not enabled yet, then show the report only if useful.

## Which tool to call

1. Full list request → `list_company_mobile_devices`.
2. This-month / due-this-month / need recharge this month → `list_due_company_mobile_devices`.
3. If the user names a month/year like `December 2026`, pass that year and month.
4. If the user says `this month` and does not name a month, pass `year=0` and `month=0` so the tool uses the current calendar month.

## Steps

1. Choose the tool from the rules above.
2. For full list, optional `search` is allowed.
3. Reply with the count and each record: mobile number, owner, provider, device, SIM, Recharge Date, Due Date, type.
4. For due reports, also say the month label from the tool.
5. If a field is empty in HRMS, show it as empty. Do not invent values.
6. If HRMS returns an auth error, say the permanent integration token or HRMS URL needs checking.

## Example reply

```text
SIMs due in December 2026: 2
- 8529637410 | Jio | Recharge Date: 2026-11-01 | Due Date: 2026-12-26 | Type: 56 Days
- 8745874584 | Airtel | Recharge Date: 2026-12-01 | Due Date: 2026-12-28 | Type: 28 Days
Read-only due report. Recharge is not applied yet.
```

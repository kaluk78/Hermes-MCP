---
name: eom-hr-calendar
description: Read HRMS birthdays and work anniversaries. Month requests use the full-month tool. Upcoming requests use the upcoming tool from today through month end. Read-only.
---

# HR calendar digest (Hermes)

## When to use

User asks for birthdays, work anniversaries, or people events, for example:
- `December people events`
- `birthdays this month`
- `work anniversaries in June 2026`
- `HR calendar for December 2026`
- `Give me upcoming birthdays`
- `Give me upcoming Work Anniversaries`

## Rules

1. Use **only** MCP tools from server `hermes-hr-calendar` (`mcp_hermes-hr-calendar_*` / `mcp_hermes_hr_calendar_*`).
2. Do **not** use salary tools from `hermes-hrms`.
3. Do **not** use productivity month-sheet tools from `hermes-productivity`.
4. Do **not** use SIM tools from `hermes-sim`.
5. Do **not** edit salary or productivity Google Sheets.
6. This step is read-only. Do **not** update HRMS.
7. Reply with the `digest` text from the tool. Do **not** rewrite names or dates.
8. If the user names a month/year like `December 2026`, pass that year and month to `list_month_people_events`.
9. If the user says `this month` and does not name a month, call `list_month_people_events` with `year=0` and `month=0`.
10. If the user asks only for birthdays, pass `type=birthdays`. If only anniversaries, pass `type=anniversaries`. Otherwise pass `type=all`.
11. `upcoming`, `coming`, `next`, `remaining`, `from today`, and similar words mean events from today onward. Call `list_upcoming_people_events`.
12. Do **not** use `list_month_people_events` for an upcoming request.
13. If the user asks for upcoming events in a later named month, call `list_month_people_events` for that month.
14. If a Slack ID is empty, still show the name from the digest. Do not invent a Slack mention.

## Steps

1. Choose the tool:
   - upcoming / coming / remaining / from today → `list_upcoming_people_events`
   - full month / this month / named month → `list_month_people_events`
2. If the tool returns `ok: false`, say the HRMS people-events API or permanent integration token needs checking.
3. Reply with the digest exactly as returned.
4. Also mention the birthday count and work-anniversary count from the tool.

## Example reply

```text
December people events
Birthdays:
- 01 Dec – Test001 user
- 02 Dec – test004 user
Work anniversaries:
- None
Birthdays: 2
Work anniversaries: 0
```

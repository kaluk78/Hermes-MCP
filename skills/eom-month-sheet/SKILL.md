---
name: eom-month-sheet
description: Create the next productivity Google Sheet month tab by duplicating the previous month, clearing data, and applying the new calendar.
---

# Productivity month sheet (Hermes)

## When to use

User asks to create a productivity worksheet / month tab / sub-sheet for a month, for example:
- `create March 2027 worksheet in Javascript Productivity`
- `create February productivity sheet in Python Productivity`
- `add March month tab`

## Rules

1. Use **only** MCP tools from server `hermes-productivity` (`mcp_hermes-productivity_*` / `mcp_hermes_productivity_*`).
2. Do **not** use salary tools from `hermes-hrms` for this task.
3. Do **not** edit the salary workbook.
4. January of a new year is created manually. If the user asks for January, explain that and stop.
5. A sheet name is required: `javascript` or `python`. If the user does not say which workbook, ask. Do not guess.
6. Call `create_productivity_month_sheet(year, month, sheet)` once the year, month, and sheet are clear.
7. If the target month tab already exists, report that and do not retry overwrite.
8. After success, tell the user the workbook, new tab name, source tab, day count, and that header + Total were kept.

## Steps

1. Parse year, month, and sheet from the user message.
2. If sheet is missing, call `list_productivity_sheets()` and ask which workbook.
3. Optional: `preview_month_calendar(year, month)` if you need to confirm days/weekends.
4. Optional: `list_productivity_month_tabs(sheet)` to see existing tabs.
5. Call `create_productivity_month_sheet(year, month, sheet)`.
6. Reply with the tool message. If the tool returns a share/permission error, tell the user to share that productivity sheet with the Google service account as Editor.

## Example reply

```text
Created February from January in Javascript Productivity - 2027.
Days: 28. Weekend strips applied for Sat/Sun.
Header and Total kept. January tab unchanged.
```

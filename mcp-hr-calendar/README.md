# hermes-hr-calendar MCP

Dedicated MCP for birthday and work-anniversary extracts from HRMS. Salary stays in `mcp-hrms`. Productivity month tabs stay in `mcp-productivity`. SIM list stays in `mcp-sim`.

This step only **reads** HRMS:

`GET /api/integration/hr-calendar/people-events`

The response includes birthdays, work anniversaries, counts, and a Slack-ready `digest`.

## Setup (Windows)

```powershell
cd E:\Arcbizz\Hermes-Agent\mcp-hr-calendar
C:\Python313\python.exe -m venv .venv
.\.venv\Scripts\pip.exe install -e .
copy .env.example .env
# set HRMS_ACCESS_TOKEN to the same permanent integration JWT
```

## Smoke test

```powershell
.\.venv\Scripts\python.exe scripts\smoke_test.py --year 2026 --month 12
```

## Tool

| Tool | Purpose |
|------|---------|
| `list_month_people_events` | Read birthdays and work anniversaries for a month from HRMS |
| `list_upcoming_people_events` | Read birthdays and work anniversaries from today through month end |

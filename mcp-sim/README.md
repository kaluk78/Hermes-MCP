# hermes-sim MCP

Dedicated MCP for company mobile device / SIM data. Salary stays in `mcp-hrms`. Productivity month tabs stay in `mcp-productivity`.

This first step only **reads** HRMS:

`GET /api/integration/hub/mobile-devices`

Each record includes `recharge_date` (last recharge date) and `due_date` (HRMS plan last valid day). It does not recharge.

## Setup (Windows)

```powershell
cd E:\Arcbizz\Hermes-Agent\mcp-sim
C:\Python313\python.exe -m venv .venv
.\.venv\Scripts\pip.exe install -e .
copy .env.example .env
# set HRMS_ACCESS_TOKEN to the same permanent integration JWT
```

## Smoke test

```powershell
.\.venv\Scripts\python.exe scripts\smoke_test.py
```

## Tool

| Tool | Purpose |
|------|---------|
| `list_company_mobile_devices` | Read full company mobile devices / SIMs from HRMS |
| `list_due_company_mobile_devices` | Read SIMs whose Due Date falls in a month |

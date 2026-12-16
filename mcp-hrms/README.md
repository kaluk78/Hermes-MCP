# hermes-hrms MCP

Dedicated MCP server for Hermes salary-sheet automation (HRMS leave / hourly leave / OT → Google Sheet `C1`, `D`, `E`, `Q`).

## Setup (Windows Python — recommended here)

WSL may lack `python3-venv`. Use Windows Python 3.13:

```powershell
cd E:\Arcbizz\Hermes-Agent\mcp-hrms
C:\Python313\python.exe -m venv .venv
.\.venv\Scripts\pip.exe install -e .
copy .env.example .env
# edit .env — set HRMS_ACCESS_TOKEN
```

Hermes (WSL) still launches this MCP via ` .venv/Scripts/python.exe ` (see `hermes-mcp-snippet.yaml`).

## Smoke test (no Hermes)

```powershell
.\.venv\Scripts\python.exe scripts\smoke_test.py
```

## Hermes

1. Copy tools from `../hermes-mcp-snippet.yaml` into `~/.hermes/config.yaml` under `mcp_servers`.
2. Put `HRMS_ACCESS_TOKEN` in `~/.hermes/.env`.
3. Optional write access: Google service account JSON + share sheet with SA email as Editor; set `GOOGLE_SERVICE_ACCOUNT_FILE`.
4. Copy skill: `cp -r ../skills/eom-salary-fill ~/.hermes/skills/` (or link).
5. Restart gateway / `hermes mcp test hermes-hrms` / `/reload mcp`.

## Tools

| Tool | Purpose |
|------|---------|
| `calculate_working_days` | C1 logic |
| `list_salary_sheet_employees` | Read Emp ID + Name from sheet |
| `resolve_hrms_employee` | Emp ID + Name → HRMS ids |
| `get_employee_salary_inputs` | One employee month inputs |
| `get_month_salary_inputs` | Full month preview (no write) |
| `fill_salary_sheet` | Preview + write C1/D/E/Q |
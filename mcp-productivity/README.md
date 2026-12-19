# hermes-productivity MCP

Dedicated MCP for productivity Google Sheet month tabs. Salary / HRMS stays in `mcp-hrms`.

## What it does

For a request like `create February 2027 worksheet in Javascript Productivity`:

1. Duplicate the previous month tab (`January`)
2. Rename to the new month and move it to the left
3. Keep header rows and the Total row
4. Clear monthly data (task text, On Leave, H/M)
5. Update column A to the new month day count
6. Add/remove day rows so Total shifts correctly
7. Apply Saturday/Sunday weekend strips

January of a new yearly workbook is created manually. Automation starts from February.

## Setup (Windows)

```powershell
cd E:\Arcbizz\Hermes-Agent\mcp-productivity
C:\Python313\python.exe -m venv .venv
.\.venv\Scripts\pip.exe install -e .
copy .env.example .env
```

Share the target spreadsheet with the service account email as Editor.

## Smoke test

```powershell
.\.venv\Scripts\python.exe scripts\smoke_test.py
.\.venv\Scripts\python.exe scripts\smoke_test.py --create 2027 2
```

## Hermes

1. Merge `../hermes-productivity-mcp-snippet.yaml` into `~/.hermes/config.yaml` under `mcp_servers`.
2. Copy skill: `skills/eom-month-sheet` → `~/.hermes/skills/eom-month-sheet`
3. Restart gateway / `/reload mcp`

## Tools

| Tool | Purpose |
|------|---------|
| `list_productivity_sheets` | List configured workbooks (`javascript`, `python`) |
| `list_productivity_month_tabs` | List tabs in one workbook |
| `preview_month_calendar` | Days + weekend days, no write |
| `create_productivity_month_sheet` | Duplicate previous month and apply calendar |

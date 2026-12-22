# Hermes-Agent (Company salary automation)

First deliverable: fill the company salary Google Sheet yellow inputs from local/company HRMS via a **dedicated Hermes MCP**.

## What's in this repo

| Path | Purpose |
|------|---------|
| `mcp-hrms/` | Dedicated MCP (HRMS + sheet C1/D/E/Q) |
| `skills/eom-salary-fill/` | Hermes skill instructions |
| `hermes-mcp-snippet.yaml` | Paste into `~/.hermes/config.yaml` |
| `mcp-productivity/` | Dedicated MCP for productivity month tabs |
| `skills/eom-month-sheet/` | Hermes skill for new month worksheets |
| `hermes-productivity-mcp-snippet.yaml` | Paste productivity MCP into Hermes config |
| `mcp-sim/` | Dedicated MCP for company mobile device / SIM list from HRMS |
| `skills/sim-device-list/` | Hermes skill for read-only SIM / mobile device list |
| `hermes-sim-mcp-snippet.yaml` | Paste SIM MCP into Hermes config |
| `mcp-hr-calendar/` | Dedicated MCP for HRMS birthday and work-anniversary extracts |
| `skills/eom-hr-calendar/` | Hermes skill for the monthly people-events digest |
| `hermes-hr-calendar-mcp-snippet.yaml` | Paste HR calendar MCP into Hermes config |
| `mcp-electricity/` | Dedicated MCP for DGVCL electricity balance check and UPI QR handoff |
| `skills/eom-electricity/` | Hermes skill for electricity balance check and top-up |
| `hermes-electricity-mcp-snippet.yaml` | Paste electricity MCP into Hermes config |

## Locked rules

- Match **Emp ID** + **Name** (case-insensitive)
- Fill only **C1** (working days), **D** leave days, **E** leave hours, **Q** OT hours
- C1 = weekdays + **0.5 last Saturday only**
- Do not touch Tax / Hold / Other Ded. / formulas / Basic

## Quick start

1. Local HRMS on `http://localhost:5000`
2. Put a fresh admin JWT in `mcp-hrms/.env` → `HRMS_ACCESS_TOKEN`
3. Install MCP (Windows):

```powershell
cd E:\Arcbizz\Hermes-Agent\mcp-hrms
C:\Python313\python.exe -m venv .venv
.\.venv\Scripts\pip.exe install -e .
.\.venv\Scripts\python.exe scripts\smoke_test.py
```

4. Wire Hermes: merge `hermes-mcp-snippet.yaml` into `~/.hermes/config.yaml`, secrets in `~/.hermes/.env`
5. Copy skill into `~/.hermes/skills/eom-salary-fill`
6. For **sheet write**: Google service account JSON + share sheet with SA email as Editor

Demo sheet ID: `1efPLBglRxK25DQh5JkD6ygvxzD-0JzZZ`

## Slack

Use existing Hermes Slack first. Create `#hermes-bot` later for production notify.
# hermes-hr-targets MCP

Keeps the current HR monthly goals and drafts the copy-paste message for the 1st of the month.

This module does not read LinkedIn and does not message HR. Hermes only stores the goal text and prepares the message.

## Setup (Windows)

```powershell
cd E:\Arcbizz\Hermes-Agent\mcp-hr-targets
py -3 -m venv .venv
.\.venv\Scripts\pip.exe install -e .
```

The live list is `data/goals.json`. It is created from the two starting goals the first time a tool runs.

## Tools

| Tool | Purpose |
|------|---------|
| `list_hr_targets` | Show the current goals |
| `add_hr_target` | Add one goal |
| `update_hr_target` | Change one goal by its number |
| `remove_hr_target` | Remove one goal by its number |
| `draft_hr_targets_message` | Draft this month's message |

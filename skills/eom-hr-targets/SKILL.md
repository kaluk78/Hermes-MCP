---
name: eom-hr-targets
description: Keep the HR monthly goal list and draft the copy-paste message. Goals are plain text. Do not read LinkedIn and do not message HR.
---

# HR monthly targets (Hermes)

## When to use

User asks about HR monthly targets, for example:
- `show monthly targets`
- `list HR targets`
- `add target: ...`
- `remove target 2`
- `update target 1: ...`
- `draft monthly targets`
- the scheduled message on the 1st of the month

## Rules

1. Use **only** MCP tools from server `hermes-hr-targets` (`mcp_hermes-hr-targets_*` / `mcp_hermes_hr_targets_*`).
2. Do **not** use electricity, salary, productivity, SIM, or HR calendar tools.
3. Goals are plain text. Do **not** open LinkedIn or count followers.
4. Do **not** send the message to HR. Only prepare the text so a person can copy it.
5. Reply with the `digest` text from the tool. Do **not** rewrite the goals.
6. `show`, `list`, or `current targets` → `list_hr_targets`.
7. `add target` → `add_hr_target` with the new sentence.
8. `update target N` → `update_hr_target`. `remove target N` or `delete target N` → `remove_hr_target`.
9. `draft`, `this month`, or the 1st-of-month schedule → `draft_hr_targets_message`.
10. If the tool returns `ok: false`, say the error and do not change the list yourself.

## Example reply

```text
HR monthly targets – January 2027

1. Increase follower on page by 200
2. Increase linkedin connection by 500
```

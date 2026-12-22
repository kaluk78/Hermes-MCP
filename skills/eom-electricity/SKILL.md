---
name: eom-electricity
description: Check the DGVCL electricity extra balance. If it is below the configured minimum, prepare a UPI QR and wait for the payment receipt. Does not pay by itself.
---

# Electricity balance check and top-up (Hermes)

## When to use

User asks to check or recharge electricity, for example:
- `check electricity balance`
- `electricity bill`
- `electricity top-up`
- `DGVCL balance`
- `paid` after a QR was already shared

## Rules

1. Use **only** MCP tools from server `hermes-electricity` (`mcp_hermes-electricity_*` / `mcp_hermes_electricity_*`).
2. Do **not** use salary tools from `hermes-hrms`.
3. Do **not** use productivity month-sheet tools from `hermes-productivity`.
4. Do **not** use SIM tools from `hermes-sim`.
5. Do **not** use HR calendar tools from `hermes-hr-calendar`.
6. Do **not** edit salary or productivity Google Sheets.
7. Do **not** complete the UPI payment. Share the QR and wait for the person to pay.
8. Consumer number, mobile number, minimum extra balance, and recharge amount come from the MCP config. Do not invent them.
9. Reply with the `digest` text from the tool. Do **not** rewrite the balance or amount.
10. Attach every screenshot and PDF path returned by the tool.
11. If the user says `paid` and a payment is already waiting, call `wait_electricity_receipt`. Do not start a new check.

## Steps

1. If the user says `paid`, call `wait_electricity_receipt`.
2. Otherwise call `run_electricity_check`.
3. If the tool returns `ok: false`, say the DGVCL portal check failed and include the error.
4. Attach the balance screenshot.
5. If `payment_required` is false, stop after the digest and screenshot.
6. If `payment_required` is true, attach the QR screenshot and say the QR expires in about 5 minutes.
7. Then call `wait_electricity_receipt`.
8. Attach the receipt screenshot and PDF if the tool returns them.
9. If payment is not completed before the wait ends, say the QR wait ended and the receipt was not captured.

## Example reply

```text
Electricity check
Outstanding amount: -11286.3
Extra balance: 11286.3
Minimum extra balance: 12000
Payment required: yes
Recharge amount: 1
Scan the UPI QR and pay. The QR expires in about 5 minutes.
```

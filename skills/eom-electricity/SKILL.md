---
name: eom-electricity
description: Check the DGVCL electricity balance. Prepare a UPI QR only when the user asks to recharge. Wait for the receipt after the person pays. Does not pay by itself.
---

# Electricity balance check and top-up (Hermes)

## When to use

User asks to check or recharge electricity, for example:
- `check electricity balance`
- `check electricity balance for consumer 123456`
- `recharge electricity`
- `recharge electricity 5000`
- `recharge electricity 2000 for consumer 123456 mobile 98xxxxxxxx`
- `paid` after a QR was already shared

## Rules

1. Use **only** MCP tools from server `hermes-electricity` (`mcp_hermes-electricity_*` / `mcp_hermes_electricity_*`).
2. Do **not** use salary tools from `hermes-hrms`.
3. Do **not** use productivity month-sheet tools from `hermes-productivity`.
4. Do **not** use SIM tools from `hermes-sim`.
5. Do **not** use HR calendar tools from `hermes-hr-calendar`.
6. Do **not** edit salary or productivity Google Sheets.
7. Do **not** complete the UPI payment. Share the QR and wait for the person to pay.
8. A balance check must **not** start a recharge. Call `run_electricity_check` only.
9. Call `recharge_electricity` only when the user asks to recharge or pay.
10. If the user does not give a consumer number or mobile number, leave those arguments empty so the default values are used. Do not ask for them.
11. If the user gives a consumer number or mobile number, pass that value.
12. If the user asks to recharge and does not give an amount, pass `amount=0` so the default amount is used, and only when recharge is needed.
13. If the user gives an amount, pass that amount. A custom amount can recharge even when the balance is at or above the minimum.
14. Reply with the `digest` text from the tool. Do **not** rewrite the balance or amount.
15. Attach every screenshot and PDF path returned by the tool, including `attachments` on an error.
16. If the user says `paid` and a QR was already shared, call `wait_electricity_receipt`. Do not start a new check or recharge.
17. Do **not** call `wait_electricity_receipt` in the same turn as the QR. Wait until the user says `paid`.

## Steps

1. If the user says `paid`, call `wait_electricity_receipt`.
2. If the user asks only to check the balance, call `run_electricity_check`.
3. If the user asks to recharge, call `recharge_electricity`.
4. If the tool returns `ok: false`, reply with the error text. If the error says the amount is less than the outstanding amount, say that amount and ask whether to try again. Do not call it a timeout.
5. Attach the screenshots returned by the tool, including a screenshot on that error.
6. If a QR was prepared, say the QR expires in about 5 minutes.
7. After the user says `paid`, attach the receipt screenshot and PDF if the tool returns them.

## Example reply

```text
Electricity check
Consumer number: 44459398877
Outstanding amount: -11289.3
Extra balance: 11289.3
Minimum extra balance: 7000
Recharge needed: no
Payment is not required at this time.
```

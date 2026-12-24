# hermes-electricity MCP

Dedicated MCP for the DGVCL Smart Meter electricity balance check and UPI top-up handoff. Salary stays in `mcp-hrms`. Productivity month tabs stay in `mcp-productivity`. SIM list stays in `mcp-sim`. HR calendar stays in `mcp-hr-calendar`.

The portal has no API. This MCP uses the browser:

`https://dgvclsmartmeter.dgvclinfra.in/portal/`

It does not complete the UPI payment. It shares the QR. A person pays on the phone.

## Setup (Windows)

```powershell
cd E:\Arcbizz\Hermes-Agent\mcp-electricity
C:\Python313\python.exe -m venv .venv
.\.venv\Scripts\pip.exe install -e .
copy .env.example .env
# set DGVCL_CONSUMER_NUMBER and DGVCL_MOBILE_NUMBER
```

## Smoke test

```powershell
.\.venv\Scripts\python.exe scripts\smoke_test.py
```

The smoke test only reads the balance. It does not start a payment.

## Tools

| Tool | Purpose |
|------|---------|
| `run_electricity_check` | Read the balance and screenshot it. Does not prepare a QR |
| `recharge_electricity` | Prepare the UPI QR when recharge is asked. Default amount is used unless a custom amount is given |
| `wait_electricity_receipt` | After the person pays, wait for the success page, screenshot it, and save a PDF |

#!/usr/bin/env bash
set -euo pipefail
python3 -m pip install --user 'mcp>=1.6.0,<2' httpx gspread google-auth
python3 - <<'PY'
import sys
sys.path.insert(0, "/mnt/e/Arcbizz/Hermes-Agent/mcp-hrms/src")
import hermes_hrms_mcp.server
print("wsl import ok", hermes_hrms_mcp.server)
PY
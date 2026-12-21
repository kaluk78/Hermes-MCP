"""Add hermes-sim to local Hermes config and copy the skill. Does not edit other MCP blocks."""

from __future__ import annotations

from pathlib import Path

CONFIG = Path.home() / ".hermes" / "config.yaml"
SKILL_SRC = Path("/mnt/e/Arcbizz/Hermes-Agent/skills/sim-device-list/SKILL.md")
SKILL_DST = Path.home() / ".hermes" / "skills" / "sim-device-list" / "SKILL.md"

BLOCK = """
  hermes-sim:
    command: "/mnt/e/Arcbizz/Hermes-Agent/mcp-sim/.venv/Scripts/python.exe"
    args:
      - "-m"
      - "hermes_sim_mcp"
    cwd: "/mnt/e/Arcbizz/Hermes-Agent/mcp-sim"
    env:
      HRMS_BASE_URL: "http://localhost:5000"
    timeout: 180
    tools:
      include:
        - list_company_mobile_devices
        - list_due_company_mobile_devices
"""

DUE_TOOL = "        - list_due_company_mobile_devices\n"
FULL_TOOL = "        - list_company_mobile_devices\n"


def main() -> None:
    text = CONFIG.read_text(encoding="utf-8")
    if "hermes-sim:" not in text:
        needle = "        - create_productivity_month_sheet\n"
        if needle not in text:
            raise SystemExit("productivity block marker not found")
        CONFIG.write_text(text.replace(needle, needle + BLOCK, 1), encoding="utf-8")
        print("CONFIG_ADDED")
    else:
        print("CONFIG_ALREADY_PRESENT")
        if "list_due_company_mobile_devices" not in text:
            if FULL_TOOL not in text:
                raise SystemExit("hermes-sim list tool marker not found")
            CONFIG.write_text(text.replace(FULL_TOOL, FULL_TOOL + DUE_TOOL, 1), encoding="utf-8")
            print("DUE_TOOL_ADDED")
        else:
            print("DUE_TOOL_ALREADY_PRESENT")
    SKILL_DST.parent.mkdir(parents=True, exist_ok=True)
    SKILL_DST.write_text(SKILL_SRC.read_text(encoding="utf-8"), encoding="utf-8")
    print("SKILL_COPIED")


if __name__ == "__main__":
    main()

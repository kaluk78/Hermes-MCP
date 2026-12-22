"""Add hermes-hr-calendar to local Hermes config and copy the skill.

Does not edit other MCP blocks.
"""

from __future__ import annotations

from pathlib import Path

CONFIG = Path.home() / ".hermes" / "config.yaml"
SKILL_SRC = Path("/mnt/e/Arcbizz/Hermes-Agent/skills/eom-hr-calendar/SKILL.md")
SKILL_DST = Path.home() / ".hermes" / "skills" / "eom-hr-calendar" / "SKILL.md"

BLOCK = """
  hermes-hr-calendar:
    command: "/mnt/e/Arcbizz/Hermes-Agent/mcp-hr-calendar/.venv/Scripts/python.exe"
    args:
      - "-m"
      - "hermes_hr_calendar_mcp"
    cwd: "/mnt/e/Arcbizz/Hermes-Agent/mcp-hr-calendar"
    env:
      HRMS_BASE_URL: "http://localhost:5000"
    timeout: 180
    tools:
      include:
        - list_month_people_events
        - list_upcoming_people_events
"""

MARKER = "        - list_due_company_mobile_devices\n"
MONTH_TOOL = "        - list_month_people_events\n"
UPCOMING_TOOL = "        - list_upcoming_people_events\n"


def main() -> None:
    text = CONFIG.read_text(encoding="utf-8")
    if "hermes-hr-calendar:" not in text:
        if MARKER not in text:
            raise SystemExit("hermes-sim due-tool marker not found")
        CONFIG.write_text(text.replace(MARKER, MARKER + BLOCK, 1), encoding="utf-8")
        print("CONFIG_ADDED")
    else:
        print("CONFIG_ALREADY_PRESENT")
        if "list_upcoming_people_events" not in text:
            if MONTH_TOOL not in text:
                raise SystemExit("hermes-hr-calendar month tool marker not found")
            CONFIG.write_text(text.replace(MONTH_TOOL, MONTH_TOOL + UPCOMING_TOOL, 1), encoding="utf-8")
            print("UPCOMING_TOOL_ADDED")
        else:
            print("UPCOMING_TOOL_ALREADY_PRESENT")
    SKILL_DST.parent.mkdir(parents=True, exist_ok=True)
    SKILL_DST.write_text(SKILL_SRC.read_text(encoding="utf-8"), encoding="utf-8")
    print("SKILL_COPIED")


if __name__ == "__main__":
    main()

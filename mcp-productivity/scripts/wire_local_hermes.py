"""One-shot local Hermes wiring for the productivity MCP. Safe to re-run."""

from __future__ import annotations

from pathlib import Path

CONFIG = Path("/home/arcbizz/.hermes/config.yaml")
SKILL_SRC = Path("/mnt/e/Arcbizz/Hermes-Agent/skills/eom-month-sheet/SKILL.md")
SKILL_DST = Path("/home/arcbizz/.hermes/skills/eom-month-sheet/SKILL.md")

BLOCK = """
  hermes-productivity:
    command: "/mnt/e/Arcbizz/Hermes-Agent/mcp-productivity/.venv/Scripts/python.exe"
    args:
      - "-m"
      - "hermes_productivity_mcp"
    cwd: "/mnt/e/Arcbizz/Hermes-Agent/mcp-productivity"
    env:
      PRODUCTIVITY_SPREADSHEET_ID: "1D_E0e-cfDvCODHCbtGKbZv1m726gNRjf0DsOFaMv2LA"
      GOOGLE_SERVICE_ACCOUNT_FILE: "/mnt/e/Arcbizz/Hermes-Agent/mcp-hrms/secrets/google-sa.json"
    timeout: 180
    tools:
      include:
        - list_productivity_month_tabs
        - preview_month_calendar
        - create_productivity_month_sheet
"""


def main() -> None:
    text = CONFIG.read_text(encoding="utf-8")
    if "hermes-productivity:" not in text:
        needle = "        - fill_salary_sheet\n"
        if needle not in text:
            raise SystemExit("Could not find hermes-hrms tool list anchor in config.yaml")
        text = text.replace(needle, needle + BLOCK, 1)
        CONFIG.write_text(text, encoding="utf-8")
        print("inserted hermes-productivity")
    else:
        print("hermes-productivity already present")

    SKILL_DST.parent.mkdir(parents=True, exist_ok=True)
    SKILL_DST.write_text(SKILL_SRC.read_text(encoding="utf-8"), encoding="utf-8")
    print("skill copied")


if __name__ == "__main__":
    main()

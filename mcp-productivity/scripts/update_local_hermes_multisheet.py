"""Update local Hermes productivity MCP config + skill for multi-sheet support."""

from __future__ import annotations

from pathlib import Path

CONFIG = Path("/home/arcbizz/.hermes/config.yaml")
SKILL_SRC = Path("/mnt/e/Arcbizz/Hermes-Agent/skills/eom-month-sheet/SKILL.md")
SKILL_DST = Path("/home/arcbizz/.hermes/skills/eom-month-sheet/SKILL.md")

OLD_ENV = """    env:
      PRODUCTIVITY_SPREADSHEET_ID: "1D_E0e-cfDvCODHCbtGKbZv1m726gNRjf0DsOFaMv2LA"
      GOOGLE_SERVICE_ACCOUNT_FILE: "/mnt/e/Arcbizz/Hermes-Agent/mcp-hrms/secrets/google-sa.json"
"""

NEW_ENV = """    env:
      PRODUCTIVITY_SHEETS: "javascript:1D_E0e-cfDvCODHCbtGKbZv1m726gNRjf0DsOFaMv2LA,python:1hry1Tc1mMuOIiCPJbMkqaL7XJq_9uvZwhWxw3ruVxU4"
      PRODUCTIVITY_SPREADSHEET_ID: "1D_E0e-cfDvCODHCbtGKbZv1m726gNRjf0DsOFaMv2LA"
      GOOGLE_SERVICE_ACCOUNT_FILE: "/mnt/e/Arcbizz/Hermes-Agent/mcp-hrms/secrets/google-sa.json"
"""

OLD_TOOLS = """      include:
        - list_productivity_month_tabs
        - preview_month_calendar
        - create_productivity_month_sheet
"""

NEW_TOOLS = """      include:
        - list_productivity_sheets
        - list_productivity_month_tabs
        - preview_month_calendar
        - create_productivity_month_sheet
"""


def main() -> None:
    text = CONFIG.read_text(encoding="utf-8")
    if "hermes-productivity:" not in text:
        raise SystemExit("hermes-productivity block not found in config.yaml")

    if OLD_ENV not in text and "PRODUCTIVITY_SHEETS:" not in text:
        raise SystemExit("Could not find current productivity env block to update")
    if OLD_ENV in text:
        text = text.replace(OLD_ENV, NEW_ENV, 1)

    if OLD_TOOLS in text:
        text = text.replace(OLD_TOOLS, NEW_TOOLS, 1)
    elif "list_productivity_sheets" not in text:
        raise SystemExit("Could not find current productivity tools list to update")

    CONFIG.write_text(text, encoding="utf-8")
    SKILL_DST.parent.mkdir(parents=True, exist_ok=True)
    SKILL_DST.write_text(SKILL_SRC.read_text(encoding="utf-8"), encoding="utf-8")
    print("local hermes productivity config and skill updated")


if __name__ == "__main__":
    main()

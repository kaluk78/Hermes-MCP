"""Add hermes-electricity to local Hermes config and copy the skill.

Does not edit other MCP blocks.
"""

from __future__ import annotations

from pathlib import Path

CONFIG = Path.home() / ".hermes" / "config.yaml"
SKILL_SRC = Path("/mnt/e/Arcbizz/Hermes-Agent/skills/eom-electricity/SKILL.md")
SKILL_DST = Path.home() / ".hermes" / "skills" / "eom-electricity" / "SKILL.md"

BLOCK = """
  hermes-electricity:
    command: "/mnt/e/Arcbizz/Hermes-Agent/mcp-electricity/.venv/Scripts/python.exe"
    args:
      - "-m"
      - "hermes_electricity_mcp"
    cwd: "/mnt/e/Arcbizz/Hermes-Agent/mcp-electricity"
    timeout: 480
    tools:
      include:
        - run_electricity_check
        - recharge_electricity
        - wait_electricity_receipt
"""

MARKER = "        - list_upcoming_people_events\n"


def main() -> None:
    text = CONFIG.read_text(encoding="utf-8")
    if "hermes-electricity:" not in text:
        if MARKER not in text:
            raise SystemExit("hermes-hr-calendar upcoming tool marker not found")
        CONFIG.write_text(text.replace(MARKER, MARKER + BLOCK, 1), encoding="utf-8")
        print("CONFIG_ADDED")
    else:
        print("CONFIG_ALREADY_PRESENT")
    SKILL_DST.parent.mkdir(parents=True, exist_ok=True)
    SKILL_DST.write_text(SKILL_SRC.read_text(encoding="utf-8"), encoding="utf-8")
    print("SKILL_COPIED")


if __name__ == "__main__":
    main()

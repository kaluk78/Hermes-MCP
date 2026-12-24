"""Add hermes-hr-targets to local Hermes config and copy the skill.

Does not edit other MCP blocks.
"""

from __future__ import annotations

from pathlib import Path

CONFIG = Path.home() / ".hermes" / "config.yaml"
SKILL_SRC = Path("/mnt/e/Arcbizz/Hermes-Agent/skills/eom-hr-targets/SKILL.md")
SKILL_DST = Path.home() / ".hermes" / "skills" / "eom-hr-targets" / "SKILL.md"

BLOCK = """
  hermes-hr-targets:
    command: "/mnt/e/Arcbizz/Hermes-Agent/mcp-hr-targets/.venv/Scripts/python.exe"
    args:
      - "-m"
      - "hermes_hr_targets_mcp"
    cwd: "/mnt/e/Arcbizz/Hermes-Agent/mcp-hr-targets"
    timeout: 60
    tools:
      include:
        - list_hr_targets
        - add_hr_target
        - update_hr_target
        - remove_hr_target
        - draft_hr_targets_message
"""

MARKER = "        - wait_electricity_receipt\n"


def main() -> None:
    text = CONFIG.read_text(encoding="utf-8")
    if "hermes-hr-targets:" not in text:
        if MARKER not in text:
            raise SystemExit("hermes-electricity receipt tool marker not found")
        CONFIG.write_text(text.replace(MARKER, MARKER + BLOCK, 1), encoding="utf-8")
        print("CONFIG_ADDED")
    else:
        print("CONFIG_ALREADY_PRESENT")
    SKILL_DST.parent.mkdir(parents=True, exist_ok=True)
    SKILL_DST.write_text(SKILL_SRC.read_text(encoding="utf-8"), encoding="utf-8")
    print("SKILL_COPIED")


if __name__ == "__main__":
    main()

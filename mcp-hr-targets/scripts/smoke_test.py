"""Check goal list, add, update, remove, and the monthly draft. Restores the saved list."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from hermes_hr_targets_mcp.goals import (  # noqa: E402
    GOALS_PATH,
    add_goal,
    draft_message,
    list_goals,
    load_goals,
    remove_goal,
    save_goals,
    update_goal,
)


def main() -> None:
    original = load_goals()
    backup = GOALS_PATH.read_text(encoding="utf-8") if GOALS_PATH.is_file() else ""
    try:
        listed = list_goals()
        assert listed["count"] == len(original)
        add_goal("Temporary smoke goal")
        update_goal(len(original) + 1, "Temporary smoke goal updated")
        remove_goal(len(original) + 1)
        restored = load_goals()
        assert restored == original, restored
        draft = draft_message()
        print(draft["digest"])
        print("SMOKE_OK")
    finally:
        if backup:
            GOALS_PATH.write_text(backup, encoding="utf-8")
        else:
            save_goals(original)


if __name__ == "__main__":
    main()

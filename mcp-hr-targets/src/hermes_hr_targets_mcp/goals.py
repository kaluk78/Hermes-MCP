"""Save and load the HR monthly goal list."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GOALS_PATH = ROOT / "data" / "goals.json"
IST = timezone(timedelta(hours=5, minutes=30))

DEFAULT_GOALS = [
    "Increase follower on page by 200",
    "Increase linkedin connection by 500",
]


class TargetError(Exception):
    """A goal change that cannot be applied."""


def _clean(text: str) -> str:
    value = " ".join(str(text).split())
    if not value:
        raise TargetError("Goal text is empty.")
    return value


def load_goals() -> list[str]:
    if not GOALS_PATH.is_file():
        save_goals(list(DEFAULT_GOALS))
        return list(DEFAULT_GOALS)
    data = json.loads(GOALS_PATH.read_text(encoding="utf-8"))
    goals = data.get("goals", [])
    if not isinstance(goals, list):
        raise TargetError("goals.json is not valid.")
    return [_clean(item) for item in goals]


def save_goals(goals: list[str]) -> None:
    GOALS_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {"goals": goals}
    GOALS_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _index(number: int, goals: list[str]) -> int:
    if number < 1 or number > len(goals):
        raise TargetError(f"No goal number {number}. Current goals: {len(goals)}.")
    return number - 1


def list_goals() -> dict:
    goals = load_goals()
    return {"goals": goals, "count": len(goals), "digest": _list_digest(goals)}


def add_goal(text: str) -> dict:
    goals = load_goals()
    goals.append(_clean(text))
    save_goals(goals)
    return list_goals()


def update_goal(number: int, text: str) -> dict:
    goals = load_goals()
    goals[_index(number, goals)] = _clean(text)
    save_goals(goals)
    return list_goals()


def remove_goal(number: int) -> dict:
    goals = load_goals()
    goals.pop(_index(number, goals))
    save_goals(goals)
    return list_goals()


def draft_message() -> dict:
    goals = load_goals()
    month = datetime.now(IST).strftime("%B %Y")
    lines = [f"HR monthly targets – {month}", ""]
    if not goals:
        lines.append("No targets are set.")
    else:
        lines.extend(f"{index}. {goal}" for index, goal in enumerate(goals, start=1))
    return {"month": month, "goals": goals, "digest": "\n".join(lines)}


def _list_digest(goals: list[str]) -> str:
    if not goals:
        return "No HR monthly targets are set."
    lines = ["Current HR monthly targets:", ""]
    lines.extend(f"{index}. {goal}" for index, goal in enumerate(goals, start=1))
    return "\n".join(lines)

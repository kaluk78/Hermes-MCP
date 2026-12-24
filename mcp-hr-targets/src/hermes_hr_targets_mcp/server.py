"""stdio MCP server: HR monthly target goals."""

from __future__ import annotations

import json
from typing import Any

from mcp.server.fastmcp import FastMCP

from .goals import TargetError, add_goal, draft_message, list_goals, remove_goal, update_goal

mcp = FastMCP(
    "hermes-hr-targets",
    instructions=(
        "Dedicated MCP for HR monthly target goals. "
        "Goals are plain text and can change. "
        "Use list_hr_targets, add_hr_target, update_hr_target, and remove_hr_target. "
        "Use draft_hr_targets_message for the monthly copy-paste message. "
        "Do not read LinkedIn and do not message HR."
    ),
)


def _ok(data: Any) -> str:
    return json.dumps({"ok": True, **data}, indent=2, ensure_ascii=False)


def _err(message: str) -> str:
    return json.dumps({"ok": False, "error": message}, indent=2, ensure_ascii=False)


@mcp.tool()
def list_hr_targets() -> str:
    """List the current HR monthly goals."""
    try:
        return _ok(list_goals())
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


@mcp.tool()
def add_hr_target(text: str) -> str:
    """Add one HR monthly goal. text is the goal sentence."""
    try:
        return _ok(add_goal(text))
    except TargetError as exc:
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


@mcp.tool()
def update_hr_target(number: int, text: str) -> str:
    """Change one HR monthly goal. number is 1 for the first goal."""
    try:
        return _ok(update_goal(number, text))
    except TargetError as exc:
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


@mcp.tool()
def remove_hr_target(number: int) -> str:
    """Remove one HR monthly goal. number is 1 for the first goal."""
    try:
        return _ok(remove_goal(number))
    except TargetError as exc:
        return _err(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


@mcp.tool()
def draft_hr_targets_message() -> str:
    """Draft this month's HR target message from the current goals."""
    try:
        return _ok(draft_message())
    except Exception as exc:  # noqa: BLE001
        return _err(str(exc))


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

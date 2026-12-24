"""Append missing MEDIA: lines for electricity screenshots and receipts.

Hermes uploads a file to chat only when the final reply names it. The model
sometimes leaves those lines out, so this plugin adds the missing ones from the
electricity tool results of the same turn. Nothing else in a reply is changed.
"""

from __future__ import annotations

import json
import os
import re
import threading

_TOOLS = ("run_electricity_check", "recharge_electricity", "wait_electricity_receipt")
_CODE = re.compile(r"```.*?```|`[^`\n]*`", re.DOTALL)
_LOCK = threading.Lock()
_PENDING: dict[str, tuple[str, list[str]]] = {}  # session_id -> (turn_id, paths)


def _find_attachments(value, found: list[str]) -> None:
    """Collect every "attachments" entry, including ones inside JSON strings."""
    if isinstance(value, str):
        if value.lstrip().startswith(("{", "[")):
            try:
                _find_attachments(json.loads(value), found)
            except ValueError:
                pass
    elif isinstance(value, list):
        for item in value:
            _find_attachments(item, found)
    elif isinstance(value, dict):
        for key, item in value.items():
            if key == "attachments" and isinstance(item, list):
                for path in item:
                    if isinstance(path, str) and path and path not in found:
                        found.append(path)
            else:
                _find_attachments(item, found)


def _collect(tool_name="", result=None, session_id="", turn_id="", **_):
    if not str(tool_name).endswith(_TOOLS):
        return
    paths: list[str] = []
    _find_attachments(result, paths)
    if not paths:
        return
    with _LOCK:
        stored_turn, stored = _PENDING.get(session_id, (turn_id, []))
        if stored_turn != turn_id:
            stored = []
        _PENDING[session_id] = (turn_id, stored + [p for p in paths if p not in stored])


def _append(response_text="", session_id="", turn_id="", **_):
    with _LOCK:
        stored_turn, paths = _PENDING.pop(session_id, (None, []))
    if stored_turn != turn_id:
        return None
    # A path written outside code formatting is already uploaded by the gateway.
    visible = _CODE.sub("", response_text)
    missing = [p for p in paths if p not in visible and os.path.isfile(p)]
    if not missing:
        return None
    return response_text.rstrip() + "\n\n" + "\n".join(f"MEDIA:{p}" for p in missing)


def register(ctx) -> None:
    ctx.register_hook("post_tool_call", _collect)
    ctx.register_hook("transform_llm_output", _append)

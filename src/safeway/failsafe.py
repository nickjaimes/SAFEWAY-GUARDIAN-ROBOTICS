"""Graceful failure for the Safeway safety kernel.

When the kernel vetoes an action, the robot must not simply freeze
mid-motion or, worse, complete the unsafe movement. The graceful-stop
sequence brings the robot to a safe, non-destructive state in three
phases:

1. **hold** — stop all motion immediately (zero force, zero speed).
2. **retract** — withdraw the end effector slowly toward a safe pose,
   away from the human and the workpiece.
3. **ask_for_help** — signal a human operator and wait. The robot does
   not resume on its own.

The actions produced here are plain dicts, in the same shape the kernel
checks, so a fail-safe action can itself be passed through the kernel
(and will pass: it commands zero force and zero speed).
"""

from __future__ import annotations

from typing import Any

#: The phases of a graceful stop, in order.
GRACEFUL_STOP_PHASES = ("hold", "retract", "ask_for_help")


def graceful_stop_action(reason: str = "") -> dict[str, Any]:
    """Build the graceful-stop action for a vetoed command.

    The returned action commands no force and no speed; its ``phases``
    list describes the hold → retract → ask-for-help sequence a
    controller should execute.
    """
    return {
        "type": "graceful_stop",
        "force_n": 0.0,
        "speed_mps": 0.0,
        "phases": [
            {"state": "hold", "force_n": 0.0, "speed_mps": 0.0},
            {"state": "retract", "direction": "toward_safe_pose", "speed_mps": 0.0},
            {"state": "ask_for_help", "signal": "operator", "resume": "manual_only"},
        ],
        "reason": reason,
    }


def hold_action(reason: str = "") -> dict[str, Any]:
    """Build a plain hold action (stop and stay), the minimal fail-safe."""
    return {
        "type": "hold",
        "force_n": 0.0,
        "speed_mps": 0.0,
        "phases": [{"state": "hold", "force_n": 0.0, "speed_mps": 0.0}],
        "reason": reason,
    }


def build_fail_safe(mode: str, reason: str = "") -> dict[str, Any]:
    """Build the fail-safe action for ``mode`` (``graceful_stop`` or ``hold``)."""
    if mode == "graceful_stop":
        return graceful_stop_action(reason)
    if mode == "hold":
        return hold_action(reason)
    raise ValueError(f"unknown fail_safe mode: {mode!r}")

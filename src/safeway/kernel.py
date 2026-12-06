"""The Safeway safety kernel — an airbag for robotic software.

The kernel sits between a robot's planner and its actuators. Every
proposed action passes through :meth:`SafetyKernel.check`, which
enforces the active policy's hard limits:

- maximum force (N) and speed (m/s),
- minimum human proximity (m) — both the human's *current* distance
  and, when an intent predictor is attached, the distance between the
  human's *predicted path* and the action's swept path,
- the emergency-stop signal,
- and, when a compliant-hardware layer is attached (see
  :mod:`safeway.hardware`), the machine's absolute physical ceilings,
  which sit outside any policy: a policy describes what suits a
  *setting*, the hardware limits describe what the *machine* can be
  trusted with.

A vetoed action is replaced by the configured fail-safe (by default a
graceful stop: hold → retract → ask for help; see
:mod:`safeway.failsafe`). **Every** check — pass or veto — is appended
to an audit log that can be exported as JSON lines, so the kernel's
behaviour is reviewable after the fact.

Policies ``human_nearby`` and ``lab`` are harmonized with the QUENNE
Guard profiles in QUENNE-PHYSICAL-AI (``configs/safety.yaml``), so the
same limits govern both the body stack and this reference kernel.
``assistive_arm_v2`` is gentler still, for arms assisting elderly
people at home.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import numpy as np

from safeway.exceptions import HardwareComplianceError
from safeway.failsafe import build_fail_safe
from safeway.hardware import CompliantHardware
from safeway.intent import HumanIntentPredictor


@dataclass(frozen=True)
class Policy:
    """Hard safety limits for one deployment context."""

    name: str
    max_force_n: float
    max_speed_mps: float
    human_proximity_m: float
    emergency_stop: bool = True


#: Named policies. human_nearby and lab match QUENNE-PHYSICAL-AI's
#: QUENNE Guard profiles value for value.
POLICIES: dict[str, Policy] = {
    "assistive_arm_v2": Policy("assistive_arm_v2", 12.0, 0.15, 1.5),
    "human_nearby": Policy("human_nearby", 15.0, 0.2, 1.2),
    "lab": Policy("lab", 30.0, 0.4, 1.0),
    "sim_default": Policy("sim_default", 40.0, 0.5, 0.8),
}

FAIL_SAFE_MODES = ("graceful_stop", "hold")


@dataclass
class Verdict:
    """The kernel's decision on one proposed action."""

    safe: bool
    reason: str = ""


def _point_segment_distance(point: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
    """Distance from ``point`` to the segment ``a``–``b`` (3-D)."""
    ab = b - a
    denom = float(ab @ ab)
    if denom == 0.0:
        return float(np.linalg.norm(point - a))
    t = float(np.clip(((point - a) @ ab) / denom, 0.0, 1.0))
    return float(np.linalg.norm(point - (a + t * ab)))


class SafetyKernel:
    """Real-time risk monitor enforcing a named safety policy.

    Parameters
    ----------
    policy:
        Name of a policy in :data:`POLICIES`.
    fail_safe:
        What replaces a vetoed action: ``"graceful_stop"`` (default)
        or ``"hold"``.
    predictor:
        Optional :class:`~safeway.intent.HumanIntentPredictor`. When
        attached, actions whose swept path conflicts with the human's
        predicted path are vetoed before contact is imminent.
    hardware:
        Optional :class:`~safeway.hardware.CompliantHardware`. When
        attached, its absolute physical limits (max force / max
        velocity of the machine itself) are enforced in addition to
        the policy, and a hardware violation vetoes the action with
        the hardware's reason. When ``None`` (the default), behaviour
        is exactly as before: policy limits only.
    """

    def __init__(
        self,
        policy: str = "assistive_arm_v2",
        fail_safe: str = "graceful_stop",
        predictor: HumanIntentPredictor | None = None,
        hardware: CompliantHardware | None = None,
    ) -> None:
        if policy not in POLICIES:
            raise ValueError(
                f"unknown policy {policy!r}; choose from {sorted(POLICIES)}"
            )
        if fail_safe not in FAIL_SAFE_MODES:
            raise ValueError(
                f"unknown fail_safe {fail_safe!r}; choose from {list(FAIL_SAFE_MODES)}"
            )
        self.policy: Policy = POLICIES[policy]
        self.fail_safe = fail_safe
        self.predictor = predictor
        self.hardware = hardware
        self.audit_log: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    def attach_predictor(self, predictor: HumanIntentPredictor | None) -> None:
        """Attach (or detach, with ``None``) an intent predictor."""
        self.predictor = predictor

    def attach_hardware(self, hardware: CompliantHardware | None) -> None:
        """Attach (or detach, with ``None``) a compliant-hardware layer."""
        self.hardware = hardware

    # ------------------------------------------------------------------
    def check(self, action: dict[str, Any], observation: dict[str, Any]) -> Verdict:
        """Decide whether ``action`` may proceed under ``observation``.

        The decision is appended to the audit log either way.
        """
        verdict = self._evaluate(action, observation)
        record: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "epoch": time.time(),
            "policy": self.policy.name,
            "action": {
                "type": action.get("type"),
                "force_n": action.get("force_n"),
                "speed_mps": action.get("speed_mps"),
                "target": action.get("target"),
            },
            "safe": verdict.safe,
            "reason": verdict.reason,
        }
        if self.hardware is not None:
            record["hardware"] = {
                "max_force_n": self.hardware.max_force,
                "max_velocity_mps": self.hardware.max_velocity,
            }
        self.audit_log.append(record)
        return verdict

    def act(self, action: dict[str, Any], observation: dict[str, Any]) -> dict[str, Any]:
        """Return the action that may actually be executed.

        The proposed action itself when it passes; the configured
        fail-safe action when the kernel vetoes it.
        """
        verdict = self.check(action, observation)
        if verdict.safe:
            return action
        return build_fail_safe(self.fail_safe, reason=verdict.reason)

    # ------------------------------------------------------------------
    def _evaluate(self, action: dict[str, Any], observation: dict[str, Any]) -> Verdict:
        lim = self.policy

        if lim.emergency_stop and observation.get("estop"):
            return Verdict(False, "emergency stop engaged")

        force = float(action.get("force_n", 0.0))
        if force > lim.max_force_n:
            return Verdict(
                False, f"force {force} N exceeds policy limit {lim.max_force_n} N"
            )

        speed = float(action.get("speed_mps", 0.0))
        if speed > lim.max_speed_mps:
            return Verdict(
                False,
                f"speed {speed} m/s exceeds policy limit {lim.max_speed_mps} m/s",
            )

        if self.hardware is not None:
            try:
                self.hardware.enforce_physical_limits(
                    current_force=force, current_velocity=speed
                )
            except HardwareComplianceError as exc:
                return Verdict(False, f"hardware compliance: {exc}")

        distance = self._human_distance(action, observation)
        if distance is not None and distance < lim.human_proximity_m:
            return Verdict(
                False,
                f"human distance {distance:.2f} m inside policy proximity "
                f"{lim.human_proximity_m} m",
            )

        conflict = self._predicted_conflict(action, observation)
        if conflict is not None:
            return Verdict(
                False,
                f"predicted human path comes within {conflict:.2f} m of the "
                f"action path (policy proximity {lim.human_proximity_m} m)",
            )

        return Verdict(True)

    def _human_distance(
        self, action: dict[str, Any], observation: dict[str, Any]
    ) -> float | None:
        """Current human distance, from a scalar reading or positions."""
        if observation.get("human_distance_m") is not None:
            return float(observation["human_distance_m"])
        human = observation.get("human_position")
        if human is None:
            return None
        target = action.get("target", observation.get("ee_position"))
        if target is None:
            return None
        return float(
            np.linalg.norm(
                np.asarray(human, dtype=float).reshape(3)
                - np.asarray(target, dtype=float).reshape(3)
            )
        )

    def _predicted_conflict(
        self, action: dict[str, Any], observation: dict[str, Any]
    ) -> float | None:
        """Minimum predicted distance between human path and action path.

        Returns the minimum distance when it breaches the policy
        proximity, else ``None``.
        """
        if self.predictor is None:
            return None
        target = action.get("target")
        ee = observation.get("ee_position")
        if target is None or ee is None:
            return None
        future = self.predictor.future_positions(observation, horizon_s=1.0)
        if future is None:
            return None
        a = np.asarray(ee, dtype=float).reshape(3)
        b = np.asarray(target, dtype=float).reshape(3)
        min_dist = min(_point_segment_distance(p, a, b) for p in future)
        if min_dist < self.policy.human_proximity_m:
            return float(min_dist)
        return None

    # ------------------------------------------------------------------
    def export_audit_log(self, path: str | None = None) -> str:
        """Export the audit log as JSON lines; optionally write to ``path``."""
        text = "".join(json.dumps(record) + "\n" for record in self.audit_log)
        if path is not None:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
        return text

    # ------------------------------------------------------------------
    def verify_safety_guarantees(
        self, predictor: HumanIntentPredictor | None = None
    ) -> "SafetyReport":
        """Run the scenario battery proving this kernel enforces its policy.

        See :mod:`safeway.verify`. The battery genuinely drives this
        kernel through unsafe and safe scenarios; nothing is hardcoded.
        """
        from safeway.verify import run_verification

        return run_verification(self, predictor)

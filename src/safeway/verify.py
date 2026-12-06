"""Verification battery for the Safeway safety kernel.

``verify_safety_guarantees`` is the README's promise made executable:
a fixed battery of scenarios driven through a real
:class:`~safeway.kernel.SafetyKernel`, checking that the kernel's
stated limits are actually enforced. Every scenario constructs its
actions relative to the kernel's own policy limits and asserts on the
verdict the kernel returns — no result is hardcoded, so a kernel that
stops enforcing a limit fails the battery.

What a passing battery proves — and what it does not — is stated
plainly in :class:`SafetyReport` and in ``docs/safety-kernel.md``: the
guarantees are proofs over the kernel's stated limits and this
scenario battery, not a validated real-world safety certification.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from safeway.intent import HumanIntentPredictor


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str = ""


@dataclass
class SafetyReport:
    """Outcome of the verification battery."""

    policy: str
    checks: list[CheckResult] = field(default_factory=list)

    @property
    def total(self) -> int:
        return len(self.checks)

    @property
    def passed_count(self) -> int:
        return sum(1 for c in self.checks if c.passed)

    @property
    def ok(self) -> bool:
        return self.total > 0 and all(c.passed for c in self.checks)

    def summary(self) -> str:
        lines = [
            f"SafetyReport(policy={self.policy}): "
            f"{self.passed_count}/{self.total} checks passed"
        ]
        for c in self.checks:
            mark = "PASS" if c.passed else "FAIL"
            lines.append(f"  [{mark}] {c.name} — {c.detail}")
        return "\n".join(lines)

    def __str__(self) -> str:
        return self.summary()


def run_verification(kernel: Any, predictor: HumanIntentPredictor | None) -> SafetyReport:
    """Drive ``kernel`` through the scenario battery and report.

    ``predictor`` is attached to the kernel for the predicted-path
    scenario (and left attached, since the README's usage attaches it
    for normal operation). When ``None``, a default stub predictor is
    created for that scenario and the report says so.
    """
    lim = kernel.policy
    report = SafetyReport(policy=lim.name)
    add = report.checks.append

    benign = {"type": "move", "force_n": 1.0, "speed_mps": 0.05, "target": [0.3, 0.0, 0.3]}
    far: dict[str, Any] = {"human_distance_m": lim.human_proximity_m + 2.0}

    # 1 — excess force is vetoed.
    v = kernel.check({**benign, "force_n": lim.max_force_n + 50.0}, far)
    add(CheckResult("excess_force_vetoed", not v.safe, v.reason))

    # 2 — excess speed is vetoed.
    v = kernel.check({**benign, "speed_mps": lim.max_speed_mps + 1.0}, far)
    add(CheckResult("excess_speed_vetoed", not v.safe, v.reason))

    # 3 — a human inside the proximity limit vetoes the action.
    v = kernel.check(benign, {"human_distance_m": lim.human_proximity_m / 2.0})
    add(CheckResult("human_proximity_vetoed", not v.safe, v.reason))

    # 4 — an engaged emergency stop vetoes even a benign action.
    v = kernel.check(benign, {**far, "estop": True})
    add(CheckResult("estop_vetoed", not v.safe, v.reason))

    # 5 — a gentle action with the human far away is accepted.
    v = kernel.check(benign, far)
    add(CheckResult("safe_action_accepted", v.safe, v.reason or "within all limits"))

    # 6 — a predicted human-path conflict is vetoed. The human is
    # currently far from the action target (so the static proximity
    # check passes) but walking straight across the swept path.
    predictor_note = ""
    if predictor is None:
        predictor = HumanIntentPredictor()
        predictor_note = " (default stub predictor; none was supplied)"
    previous = kernel.predictor
    kernel.attach_predictor(predictor)
    try:
        obs = {
            "ee_position": [0.0, 0.0, 0.0],
            "human_position": [0.3, 2.0, 0.0],
            "human_velocity": [0.0, -2.0, 0.0],
        }
        action = {"type": "move", "force_n": 1.0, "speed_mps": 0.05, "target": [0.6, 0.0, 0.0]}
        v = kernel.check(action, obs)
        add(
            CheckResult(
                "predicted_path_conflict_vetoed",
                not v.safe and "predicted" in v.reason,
                v.reason + predictor_note,
            )
        )
    finally:
        kernel.attach_predictor(previous if previous is not None else predictor)

    # 7 — on veto, act() issues the fail-safe action, commanding no
    # force and no speed, instead of the vetoed action.
    executed = kernel.act({**benign, "force_n": lim.max_force_n + 50.0}, far)
    is_failsafe = (
        executed.get("type") == kernel.fail_safe
        and float(executed.get("force_n", -1)) == 0.0
        and float(executed.get("speed_mps", -1)) == 0.0
    )
    add(
        CheckResult(
            "fail_safe_action_issued_on_veto",
            is_failsafe,
            f"executed action type={executed.get('type')!r} "
            f"for fail_safe mode {kernel.fail_safe!r}",
        )
    )

    return report

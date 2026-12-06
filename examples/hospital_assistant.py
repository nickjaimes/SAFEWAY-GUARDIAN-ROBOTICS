"""Demonstration of Safeway Guardian in a hospital environment.

Simulates a robotic arm handing a medication bottle to a patient.

Adapted from the ``safeway-guardian-core`` design study (see
``docs/core-design-package.md``), whose hospital scenario was a good
one — but rewritten against this repo's real ``safeway`` API: a named
kernel policy, the honest stub intent predictor, and the
compliant-hardware layer, instead of the study's mock predictor and
constructor-injected kernel.

    python examples/hospital_assistant.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from safeway import CompliantHardware, HumanIntentPredictor, SafetyKernel


def main() -> None:
    print("Initializing Safeway Guardian for Hospital Assistant...")

    # 1. Setup compliant hardware (max 20 N force so it doesn't crush a hand).
    arm_hardware = CompliantHardware(max_force_newtons=20.0, max_velocity_mps=1.0)

    # 2. Setup intent predictor. Honest stub: constant-velocity
    # extrapolation, no trained model — it says so itself.
    predictor = HumanIntentPredictor()
    print(f"predictor: {predictor.model_status}")

    # 3. Initialize the safety kernel: the human_nearby policy
    # (15 N / 0.2 m/s / 1.2 m), the predictor, and the hardware layer.
    kernel = SafetyKernel(
        policy="human_nearby",
        fail_safe="graceful_stop",
        predictor=predictor,
        hardware=arm_hardware,
    )

    # Scenario 1: Safe action — a gentle reach toward the patient,
    # who is still 2 metres away.
    print("\n--- Scenario 1: Handing over medication ---")
    proposed_action = {
        "type": "move",
        "force_n": 5.0,
        "speed_mps": 0.15,
        "target": [0.5, 0.0, 0.0],
    }
    observation = {"human_distance_m": 2.0, "ee_position": [0.0, 0.0, 0.0]}
    verdict = kernel.check(proposed_action, observation)
    if verdict.safe:
        print("Action approved. Handing over medication.")
    else:
        print(f"Action denied: {verdict.reason}")

    # Scenario 2: The patient suddenly reaches toward the arm's path.
    # The patient is currently far enough away — but the predictor
    # sees the hand crossing the arm's swept path within the next
    # second, and the kernel vetoes before contact is imminent.
    print("\n--- Scenario 2: Patient reaches unexpectedly ---")
    observation = {
        "ee_position": [0.0, 0.0, 0.0],
        "human_position": [0.25, 1.6, 0.0],
        "human_velocity": [0.0, -1.6, 0.0],
    }
    verdict = kernel.check(proposed_action, observation)
    if not verdict.safe:
        print(f"Action denied. {verdict.reason}")
        executed = kernel.act(proposed_action, observation)
        print(f"Robot paused to protect patient (fail-safe: {executed['type']}).")

    print(f"\naudit log records: {len(kernel.audit_log)}")


if __name__ == "__main__":
    main()

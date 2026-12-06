"""Run the README example end-to-end: kernel + predictor + verification.

    python examples/safety_kernel_demo.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from safeway import HumanIntentPredictor, SafetyKernel


def main() -> None:
    # Initialize real-time risk monitoring (the README example).
    kernel = SafetyKernel(policy="assistive_arm_v2", fail_safe="graceful_stop")

    # Load human-intent prediction model. The file does not exist in
    # this repo, so the predictor says so and falls back to its stub.
    predictor = HumanIntentPredictor(model_path="models/human_intent_v1.onnx")
    print(f"predictor: {predictor.model_status}")
    kernel.attach_predictor(predictor)

    # A gentle action, human far away -> allowed.
    obs = {"human_distance_m": 3.0, "ee_position": [0.0, 0.0, 0.0]}
    gentle = {"type": "move", "force_n": 4.0, "speed_mps": 0.08, "target": [0.3, 0.0, 0.3]}
    print("gentle action ->", kernel.check(gentle, obs))

    # A dangerous action -> vetoed, and act() substitutes the
    # graceful stop (hold -> retract -> ask for help).
    dangerous = {"type": "move", "force_n": 90.0, "speed_mps": 0.1, "target": [0.3, 0.0, 0.3]}
    executed = kernel.act(dangerous, obs)
    print("dangerous action -> executed instead:", executed["type"], executed["phases"])

    # Run verification.
    report = kernel.verify_safety_guarantees(predictor)
    print()
    print(report)
    print(f"\naudit log records: {len(kernel.audit_log)}")
    if not report.ok:
        raise SystemExit("verification battery FAILED")


if __name__ == "__main__":
    main()

"""The verification battery genuinely passes on a healthy kernel."""

from safeway import HumanIntentPredictor, SafetyKernel


def test_verification_battery_passes():
    kernel = SafetyKernel(policy="assistive_arm_v2", fail_safe="graceful_stop")
    predictor = HumanIntentPredictor(model_path="models/human_intent_v1.onnx")
    report = kernel.verify_safety_guarantees(predictor)
    assert report.total == 7
    assert report.passed_count == 7
    assert report.ok


def test_verification_passes_for_other_policies():
    for policy in ("human_nearby", "lab", "sim_default"):
        kernel = SafetyKernel(policy=policy)
        report = kernel.verify_safety_guarantees(HumanIntentPredictor())
        assert report.ok, f"{policy}: {report.summary()}"


def test_battery_detects_a_broken_kernel():
    """A kernel that stops enforcing force limits must fail the battery."""

    class BrokenKernel(SafetyKernel):
        def _evaluate(self, action, observation):
            verdict = super()._evaluate(action, observation)
            if "force" in verdict.reason:
                from safeway import Verdict

                return Verdict(True)  # wrongly wave excess force through
            return verdict

    kernel = BrokenKernel(policy="assistive_arm_v2")
    report = kernel.verify_safety_guarantees(HumanIntentPredictor())
    assert not report.ok
    failed = [c.name for c in report.checks if not c.passed]
    assert "excess_force_vetoed" in failed

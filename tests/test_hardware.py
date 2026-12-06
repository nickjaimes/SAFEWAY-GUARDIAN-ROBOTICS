"""The compliant-hardware layer: physical ceilings, enforced twice over.

The hardware layer comes from the safeway-guardian-core design study
(see docs/core-design-package.md): the machine's own physical limits
sit outside any policy, and exceeding them is a compliance failure,
not just a policy veto.
"""

import pytest

from safeway import (
    CompliantHardware,
    HardwareComplianceError,
    SafetyError,
    SafetyKernel,
)

BENIGN = {"type": "move", "force_n": 1.0, "speed_mps": 0.05, "target": [0.3, 0.0, 0.3]}
FAR = {"human_distance_m": 5.0}


def test_within_limits_passes():
    hw = CompliantHardware(max_force_newtons=50.0, max_velocity_mps=2.0)
    assert hw.enforce_physical_limits(current_force=10.0, current_velocity=0.5) is True


def test_excess_force_raises():
    hw = CompliantHardware(max_force_newtons=50.0, max_velocity_mps=2.0)
    with pytest.raises(HardwareComplianceError):
        hw.enforce_physical_limits(current_force=100.0, current_velocity=0.5)


def test_excess_velocity_raises():
    hw = CompliantHardware(max_force_newtons=50.0, max_velocity_mps=2.0)
    with pytest.raises(HardwareComplianceError):
        hw.enforce_physical_limits(current_force=10.0, current_velocity=3.0)


def test_hardware_error_is_a_safety_error():
    hw = CompliantHardware(max_force_newtons=50.0, max_velocity_mps=2.0)
    with pytest.raises(SafetyError):
        hw.enforce_physical_limits(current_force=100.0, current_velocity=0.5)


def test_kernel_vetoes_action_the_policy_would_allow():
    """Policy allows 40 N (sim_default); the machine itself only allows 20 N."""
    hw = CompliantHardware(max_force_newtons=20.0, max_velocity_mps=1.0)
    k = SafetyKernel(policy="sim_default", hardware=hw)
    v = k.check({**BENIGN, "force_n": 30.0}, FAR)
    assert not v.safe
    assert "hardware compliance" in v.reason
    assert "Physical limits exceeded" in v.reason


def test_kernel_hardware_veto_is_in_the_audit_log():
    hw = CompliantHardware(max_force_newtons=20.0, max_velocity_mps=1.0)
    k = SafetyKernel(policy="sim_default", hardware=hw)
    k.check({**BENIGN, "force_n": 30.0}, FAR)
    assert len(k.audit_log) == 1
    record = k.audit_log[0]
    assert record["safe"] is False
    assert "hardware compliance" in record["reason"]
    assert record["hardware"] == {"max_force_n": 20.0, "max_velocity_mps": 1.0}


def test_kernel_act_substitutes_fail_safe_on_hardware_veto():
    hw = CompliantHardware(max_force_newtons=20.0, max_velocity_mps=1.0)
    k = SafetyKernel(policy="sim_default", hardware=hw)
    executed = k.act({**BENIGN, "force_n": 30.0}, FAR)
    assert executed["type"] == "graceful_stop"
    assert executed["force_n"] == 0.0


def test_kernel_without_hardware_is_unchanged():
    """No hardware layer: the same 30 N action under sim_default passes."""
    k = SafetyKernel(policy="sim_default")
    v = k.check({**BENIGN, "force_n": 30.0}, FAR)
    assert v.safe
    assert "hardware" not in k.audit_log[0]

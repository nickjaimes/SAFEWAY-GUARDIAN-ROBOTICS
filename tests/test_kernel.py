"""The kernel enforces its policy limits, and logs every decision."""

import json

from safeway import SafetyKernel

BENIGN = {"type": "move", "force_n": 1.0, "speed_mps": 0.05, "target": [0.3, 0.0, 0.3]}
FAR = {"human_distance_m": 5.0}


def kernel() -> SafetyKernel:
    return SafetyKernel(policy="assistive_arm_v2", fail_safe="graceful_stop")


def test_unsafe_force_rejected():
    k = kernel()
    v = k.check({**BENIGN, "force_n": k.policy.max_force_n + 1.0}, FAR)
    assert not v.safe
    assert "force" in v.reason


def test_unsafe_speed_rejected():
    k = kernel()
    v = k.check({**BENIGN, "speed_mps": k.policy.max_speed_mps + 0.5}, FAR)
    assert not v.safe
    assert "speed" in v.reason


def test_proximity_rejected():
    k = kernel()
    v = k.check(BENIGN, {"human_distance_m": k.policy.human_proximity_m - 0.1})
    assert not v.safe
    assert "proximity" in v.reason


def test_estop_rejected():
    k = kernel()
    v = k.check(BENIGN, {**FAR, "estop": True})
    assert not v.safe
    assert "emergency stop" in v.reason


def test_safe_action_accepted():
    k = kernel()
    v = k.check(BENIGN, FAR)
    assert v.safe


def test_act_substitutes_graceful_stop_on_veto():
    k = kernel()
    executed = k.act({**BENIGN, "force_n": 500.0}, FAR)
    assert executed["type"] == "graceful_stop"
    assert executed["force_n"] == 0.0
    assert executed["speed_mps"] == 0.0
    assert [p["state"] for p in executed["phases"]] == ["hold", "retract", "ask_for_help"]


def test_audit_log_records_every_check():
    k = kernel()
    k.check(BENIGN, FAR)
    k.check({**BENIGN, "force_n": 500.0}, FAR)
    k.check(BENIGN, {**FAR, "estop": True})
    assert len(k.audit_log) == 3
    assert [r["safe"] for r in k.audit_log] == [True, False, False]

    lines = k.export_audit_log().strip().splitlines()
    assert len(lines) == 3
    records = [json.loads(line) for line in lines]
    assert records[0]["policy"] == "assistive_arm_v2"
    assert "timestamp" in records[0]

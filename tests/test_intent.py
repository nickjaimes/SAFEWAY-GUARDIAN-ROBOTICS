"""The intent predictor is an honest stub — it never fakes a model."""

import numpy as np

from safeway import HumanIntentPredictor


def test_missing_model_file_is_reported_plainly(tmp_path):
    missing = tmp_path / "models" / "human_intent_v1.onnx"
    p = HumanIntentPredictor(model_path=str(missing))
    assert p.model_loaded is False
    assert p.uses_stub is True
    assert "not found" in p.model_status
    assert "stub" in p.model_status


def test_no_model_path_uses_stub():
    p = HumanIntentPredictor()
    assert p.model_loaded is False
    assert p.uses_stub is True


def test_constant_velocity_extrapolation():
    p = HumanIntentPredictor()
    obs = {"human_position": [0.0, 0.0, 0.0], "human_velocity": [1.0, 0.0, 0.0]}
    future = p.future_positions(obs, horizon_s=1.0, dt=0.5)
    assert future is not None
    assert future.shape == (3, 3)
    assert np.allclose(future[-1], [1.0, 0.0, 0.0])


def test_no_human_tracked_returns_none():
    p = HumanIntentPredictor()
    assert p.future_positions({}, horizon_s=1.0) is None
    record = p.predict({}, horizon_s=1.0)
    assert record["method"] == "constant_velocity_stub"
    assert record["predicted_positions"] == []
